import { Button } from "../components/Shell";
import { Overlay } from "../components/Overlay";
import type { Hold, HoldRole } from "../types";

const MODES: HoldRole[] = ["start", "used", "finish", "off"];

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
  const finishes = holds.filter((hold) => hold.role === "finish").length;
  const ready = starts >= 2 && finishes >= 1;

  return (
    <main className="panel">
      <Overlay src={src} width={width} height={height} holds={holds} onTap={onTap} />
      <div className="mode-row">
        {MODES.map((item) => (
          <Button key={item} variant="mode" active={mode === item} onClick={() => onMode(item)}>
            {item}
          </Button>
        ))}
        <Button variant="mode" active={mode === "add"} onClick={() => onMode("add")}>
          Add
        </Button>
      </div>
      <p className="hint">
        {holds.length === 0
          ? "No holds came back from this photo. Add them on the wall — two starts, used holds, and a finish."
          : "Detection proposes; holds start unmarked. Tap to mark start, used, or finish. 2 start · 1 finish."}
      </p>
      {error ? <p className="banner banner--error">{error}</p> : null}
      <Button onClick={onContinue} disabled={!ready}>
        These are the holds
      </Button>
      <Button variant="ghost" onClick={onRetake}>
        Different photo
      </Button>
    </main>
  );
}
