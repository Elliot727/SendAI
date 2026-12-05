import { Button } from "../components/Shell";
import { Overlay } from "../components/Overlay";
import { FONT_GRADES, type Hold, type ReachAs } from "../types";

type Props = {
  src: string;
  width: number;
  height: number;
  holds: Hold[];
  heightCm: string;
  grade: string;
  ape: string;
  wingspan: string;
  reachAs: ReachAs;
  scaleLength: string;
  cueA: [number, number] | null;
  cueB: [number, number] | null;
  error: string | null;
  busy: boolean;
  onHeight: (value: string) => void;
  onGrade: (value: string) => void;
  onApe: (value: string) => void;
  onWingspan: (value: string) => void;
  onReachAs: (value: ReachAs) => void;
  onScaleLength: (value: string) => void;
  onTap: (x: number, y: number) => void;
  onPlan: () => void;
  onBack: () => void;
};

export function Body(props: Props) {
  const cueReady = Boolean(props.cueA && props.cueB);
  const heightOk = Number(props.heightCm) >= 100 && Number(props.heightCm) <= 230;
  const reachOk = props.reachAs === "ape_index" || Number(props.wingspan) > 0;
  const scaleOk = !cueReady || Number(props.scaleLength) > 0;
  const canPlan = heightOk && reachOk && scaleOk && !props.busy;

  return (
    <main className="panel">
      <Overlay
        src={props.src}
        width={props.width}
        height={props.height}
        holds={props.holds.filter((hold) => hold.role !== "off")}
        cue={{ a: props.cueA, b: props.cueB }}
        onTap={(x, y) => props.onTap(x, y)}
      />
      <p className="hint">
        Tap two points on a known length. Distances come from that line. Skip it and centimetres use a
        12 cm hold-width assumption.
      </p>
      <div className="fields">
        <label>
          Height cm
          <input
            inputMode="decimal"
            value={props.heightCm}
            autoComplete="off"
            onChange={(event) => props.onHeight(event.target.value)}
          />
        </label>
        <label>
          Font grade
          <select value={props.grade} onChange={(event) => props.onGrade(event.target.value)}>
            {FONT_GRADES.map((grade) => (
              <option key={grade} value={grade}>
                {grade}
              </option>
            ))}
          </select>
        </label>
        {props.reachAs === "ape_index" ? (
          <label>
            Ape index cm
            <input
              inputMode="decimal"
              value={props.ape}
              autoComplete="off"
              onChange={(event) => props.onApe(event.target.value)}
            />
          </label>
        ) : (
          <label>
            Wingspan cm
            <input
              inputMode="decimal"
              value={props.wingspan}
              autoComplete="off"
              onChange={(event) => props.onWingspan(event.target.value)}
            />
          </label>
        )}
        <label>
          Reach as
          <select value={props.reachAs} onChange={(event) => props.onReachAs(event.target.value as ReachAs)}>
            <option value="ape_index">Ape index</option>
            <option value="wingspan">Wingspan</option>
          </select>
        </label>
        <label>
          Scale length cm
          <input
            inputMode="decimal"
            value={props.scaleLength}
            autoComplete="off"
            onChange={(event) => props.onScaleLength(event.target.value)}
          />
        </label>
      </div>
      <p className="fine">
        {cueReady
          ? "Scale cue set on the photo."
          : "No cue yet — centimetres will use a 12 cm hold-width assumption."}
      </p>
      {props.error ? (
        <p className="banner banner--error" role="alert">
          {props.error}
        </p>
      ) : null}
      <Button onClick={props.onPlan} disabled={!canPlan}>
        {props.busy ? "Building…" : "Build the sequence"}
      </Button>
      <Button variant="ghost" onClick={props.onBack}>
        Back to holds
      </Button>
    </main>
  );
}
