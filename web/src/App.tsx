import { useRef, useState } from "react";
import { detectWall, planBeta } from "./api";
import { Shell } from "./components/Shell";
import { Beta } from "./screens/Beta";
import { Body } from "./screens/Body";
import { Capture } from "./screens/Capture";
import { Colour } from "./screens/Colour";
import { Confirm } from "./screens/Confirm";
import type { Cluster, Hold, HoldRole, Move, ReachAs, Step } from "./types";

type Session = {
  src: string;
  width: number;
  height: number;
  holds: Hold[];
  clusters: Cluster[];
};

function asBare(holds: Hold[]): Omit<Hold, "role">[] {
  return holds.map((hold) => ({
    id: hold.id,
    cx: hold.cx,
    cy: hold.cy,
    radius: hold.radius,
    hue: hold.hue,
    cluster_id: hold.cluster_id,
    bbox: hold.bbox,
    contour: hold.contour,
  }));
}

/** Detection proposes geometry only. Nothing is in the problem until the climber taps it. */
function asUnconfirmed(holds: Omit<Hold, "role">[], clusterId: string | null): Hold[] {
  return holds
    .filter((hold) => !clusterId || hold.cluster_id === clusterId || hold.cluster_id === "manual")
    .map((hold) => ({ ...hold, role: "off" as const }));
}

function previewSrc(jpeg: string): string {
  return `data:image/jpeg;base64,${jpeg}`;
}

export function App() {
  const [step, setStep] = useState<Step>("capture");
  const [error, setError] = useState<string | null>(null);
  const [readingSrc, setReadingSrc] = useState<string | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [clusterId, setClusterId] = useState<string | null>(null);
  const [mode, setMode] = useState<HoldRole | "add">("start");
  const [heightCm, setHeightCm] = useState("");
  const [grade, setGrade] = useState("6B");
  const [ape, setApe] = useState("0");
  const [wingspan, setWingspan] = useState("");
  const [reachAs, setReachAs] = useState<ReachAs>("ape_index");
  const [scaleLength, setScaleLength] = useState("40");
  const [cueA, setCueA] = useState<[number, number] | null>(null);
  const [cueB, setCueB] = useState<[number, number] | null>(null);
  const [moves, setMoves] = useState<Move[]>([]);
  const [moveIndex, setMoveIndex] = useState(1);
  const [busy, setBusy] = useState(false);
  const added = useRef(0);

  function forgetReading() {
    if (readingSrc) URL.revokeObjectURL(readingSrc);
    setReadingSrc(null);
  }

  function reset() {
    forgetReading();
    setSession(null);
    setClusterId(null);
    setMode("start");
    setCueA(null);
    setCueB(null);
    setMoves([]);
    setMoveIndex(1);
    setError(null);
    setBusy(false);
    setStep("capture");
  }

  async function onFile(file: File) {
    setError(null);
    forgetReading();
    const blobSrc = URL.createObjectURL(file);
    setReadingSrc(blobSrc);
    setStep("reading");
    try {
      const result = await detectWall(file);
      URL.revokeObjectURL(blobSrc);
      setReadingSrc(null);
      const next: Session = {
        src: previewSrc(result.preview_jpeg),
        width: result.image_width,
        height: result.image_height,
        holds: asUnconfirmed(result.holds, null),
        clusters: result.clusters,
      };
      if (result.clusters.length > 1) {
        setClusterId(result.clusters[0]?.id ?? null);
        setSession(next);
        setStep("colour");
      } else {
        const cluster = result.clusters[0]?.id ?? null;
        setClusterId(cluster);
        setSession({
          ...next,
          holds: asUnconfirmed(result.holds, cluster),
        });
        setStep("confirm");
      }
    } catch (err) {
      URL.revokeObjectURL(blobSrc);
      setReadingSrc(null);
      setError(err instanceof Error ? err.message : "Could not read that photo.");
      setStep("capture");
    }
  }

  function onConfirmTap(x: number, y: number, hold: Hold | null) {
    if (!session) return;
    if (mode === "add" && !hold) {
      added.current += 1;
      const id = `added-${added.current}`;
      const radius = Math.max(session.width, session.height) * 0.018;
      const next: Hold = {
        id,
        cx: x,
        cy: y,
        radius,
        hue: 0,
        cluster_id: "manual",
        bbox: [x - radius, y - radius, radius * 2, radius * 2],
        contour: [],
        role: "used",
      };
      setSession({ ...session, holds: [...session.holds, next] });
      return;
    }
    if (!hold) return;
    const role: HoldRole = mode === "add" ? "used" : mode;
    setSession({
      ...session,
      holds: session.holds.map((item) => (item.id === hold.id ? { ...item, role } : item)),
    });
  }

  async function onPlan() {
    if (!session) return;
    const height = Number(heightCm);
    if (!Number.isFinite(height) || height < 100 || height > 230) {
      setError("Height must be between 100 and 230 cm.");
      return;
    }
    if (reachAs === "wingspan") {
      const span = Number(wingspan);
      if (!Number.isFinite(span) || span <= 0) {
        setError("Enter your wingspan in centimetres.");
        return;
      }
    }
    if ((cueA && !cueB) || (!cueA && cueB)) {
      setError("Tap two points on a known length, or clear the scale line.");
      return;
    }
    if (cueA && cueB && !(Number(scaleLength) > 0)) {
      setError("Enter the length of the scale line in centimetres.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const result = await planBeta({
        holds: session.holds,
        height_cm: height,
        grade,
        ape_index_cm: reachAs === "ape_index" ? Number(ape || 0) : null,
        wingspan_cm: reachAs === "wingspan" ? Number(wingspan) : null,
        reach_as: reachAs,
        cue_a: cueA,
        cue_b: cueB,
        cue_length_cm: Number(scaleLength) || null,
      });
      setMoves(result.moves);
      setMoveIndex(result.moves[0]?.index ?? 1);
      setStep("beta");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not build a sequence.");
    } finally {
      setBusy(false);
    }
  }

  const stepLabel =
    step === "capture" || step === "reading"
      ? "Wall"
      : step === "colour"
        ? "Colour"
        : step === "confirm"
          ? "Holds"
          : step === "body"
            ? "Body"
            : "Beta";

  return (
    <Shell step={stepLabel}>
      {step === "capture" ? <Capture error={error} onFile={onFile} /> : null}
      {step === "reading" ? (
        <main className="panel" aria-busy="true">
          {readingSrc ? (
            <div className="stage">
              <div className="stage__frame">
                <img src={readingSrc} alt="Gym wall" className="stage__photo stage__photo--reading" />
              </div>
            </div>
          ) : null}
          <p className="kicker kicker--pulse">Reading holds</p>
        </main>
      ) : null}
      {step === "colour" && session ? (
        <Colour
          src={session.src}
          width={session.width}
          height={session.height}
          holds={session.holds}
          clusters={session.clusters}
          selected={clusterId ?? ""}
          onSelect={(id) => setClusterId(id)}
          onContinue={() => {
            if (!session) return;
            setSession({
              ...session,
              holds: asUnconfirmed(asBare(session.holds), clusterId),
            });
            setStep("confirm");
          }}
        />
      ) : null}
      {step === "confirm" && session ? (
        <Confirm
          src={session.src}
          width={session.width}
          height={session.height}
          holds={session.holds}
          mode={mode}
          error={error}
          onMode={setMode}
          onTap={onConfirmTap}
          onContinue={() => {
            setError(null);
            setStep("body");
          }}
          onRetake={reset}
        />
      ) : null}
      {step === "body" && session ? (
        <Body
          src={session.src}
          width={session.width}
          height={session.height}
          holds={session.holds}
          heightCm={heightCm}
          grade={grade}
          ape={ape}
          wingspan={wingspan}
          reachAs={reachAs}
          scaleLength={scaleLength}
          cueA={cueA}
          cueB={cueB}
          error={error}
          busy={busy}
          onHeight={setHeightCm}
          onGrade={setGrade}
          onApe={setApe}
          onWingspan={setWingspan}
          onReachAs={setReachAs}
          onScaleLength={setScaleLength}
          onTap={(x, y) => {
            if (!cueA) setCueA([x, y]);
            else if (!cueB) setCueB([x, y]);
            else {
              setCueA([x, y]);
              setCueB(null);
            }
          }}
          onPlan={onPlan}
          onBack={() => {
            setError(null);
            setStep("confirm");
          }}
        />
      ) : null}
      {step === "beta" && session ? (
        <Beta
          src={session.src}
          width={session.width}
          height={session.height}
          holds={session.holds}
          moves={moves}
          index={moveIndex}
          onIndex={setMoveIndex}
          onReset={reset}
        />
      ) : null}
    </Shell>
  );
}
