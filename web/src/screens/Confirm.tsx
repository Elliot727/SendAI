import { Button } from "../components/Shell";
import { Overlay } from "../components/Overlay";
import type { Hold, HoldRole } from "../types";

const MODES: { id: HoldRole | "add"; label: string }[] = [
  { id: "start", label: "Start" },
  { id: "used", label: "Used" },
  { id: "finish", label: "Finish" },
  { id: "off", label: "Off" },
  { id: "add", label: "Add" },
];

type Props = {
  src: string;
  width: number;
  height: number;
  holds: Hold[];
  mode: HoldRole | "add";
  error: string | null;
  onMode: (mode: HoldRole | "add") => void;
  onTap: (x: number, y: number, hold: Hold | null) => void;
  onContinue: () => void;
  onRetake: () => void;
};

export function Confirm({ src, width, height, holds, mode, error, onMode, onTap, onContinue, onRetake }: Props) {
  const starts = holds.filter((hold) => hold.role === "start").length;
  const used = holds.filter((hold) => hold.role === "used").length;
  const finishes = holds.filter((hold) => hold.role === "finish").length;
  const ready = starts >= 2 && finishes >= 1;
  const empty = holds.length === 0;

  return (
    <main className="panel">
      <Overlay src={src} width={width} height={height} holds={holds} onTap={onTap} />
      <div className="mode-row" role="tablist" aria-label="Hold role">
        {MODES.map((item) => (
          <Button key={item.id} variant="mode" active={mode === item.id} onClick={() => onMode(item.id)}>
            {item.label}
          </Button>
        ))}
      </div>
      <p className="counts" aria-live="polite">
        {starts} start · {used} used · {finishes} finish
      </p>
      <ul className="legend">
        <li>
          <span className="swatch swatch--start" />
          Start
        </li>
        <li>
          <span className="swatch swatch--used" />
          Used
        </li>
        <li>
          <span className="swatch swatch--finish" />
          Finish
        </li>
        <li>
          <span className="swatch swatch--off" />
          Off
        </li>
      </ul>
      <p className="hint">
        {empty
          ? "No holds came back from this photo. Use Add to place them — two starts, the holds in the problem, and a finish."
          : "Holds start unmarked. Nothing is in the problem until you tap it. Off leaves a hold out. Add places a missed hold."}
      </p>
      {error ? (
        <p className="banner banner--error" role="alert">
          {error}
        </p>
      ) : null}
      <Button onClick={onContinue} disabled={!ready}>
        These are the holds
      </Button>
      <Button variant="ghost" onClick={onRetake}>
        Different photo
      </Button>
    </main>
  );
}
