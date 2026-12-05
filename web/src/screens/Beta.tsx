import { Button } from "../components/Shell";
import { Overlay } from "../components/Overlay";
import type { Hold, Move } from "../types";

type Props = {
  src: string;
  width: number;
  height: number;
  holds: Hold[];
  moves: Move[];
  index: number;
  onIndex: (index: number) => void;
  onReset: () => void;
};

function styleLabel(style: string): string {
  return style.replaceAll("_", " ");
}

export function Beta({ src, width, height, holds, moves, index, onIndex, onReset }: Props) {
  const current = moves.find((move) => move.index === index) ?? null;
  const empty = moves.length === 0;

  return (
    <main className="panel">
      <Overlay
        src={src}
        width={width}
        height={height}
        holds={holds.filter((hold) => hold.role !== "off")}
        moves={moves}
        currentMove={current?.index}
      />
      {empty ? (
        <div className="empty">
          <p className="kicker">Sequence</p>
          <p className="hint">
            No sequence from these holds and this reach. Check start, finish, and the scale cue, then
            build again.
          </p>
        </div>
      ) : (
        <>
          <p className="kicker">
            Move {index} of {moves.length}
            {current ? ` · ${styleLabel(current.style)} · ${current.grip}` : ""}
          </p>
          <p className="copy">{current?.copy}</p>
          <div className="pager">
            <Button variant="ghost" onClick={() => onIndex(Math.max(1, index - 1))} disabled={index <= 1}>
              Previous
            </Button>
            <Button onClick={() => onIndex(Math.min(moves.length, index + 1))} disabled={index >= moves.length}>
              Next
            </Button>
          </div>
        </>
      )}
      <Button variant="ghost" onClick={onReset}>
        Another problem
      </Button>
    </main>
  );
}
