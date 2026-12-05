import type { PointerEvent } from "react";
import type { Hold, HoldRole, Move } from "../types";

type Cue = {
  a: [number, number] | null;
  b: [number, number] | null;
};

type Props = {
  src: string;
  width: number;
  height: number;
  holds: Hold[];
  activeCluster?: string | null;
  moves?: Move[];
  currentMove?: number;
  cue?: Cue;
  onTap?: (imageX: number, imageY: number, hold: Hold | null) => void;
};

const ROLE_STROKE: Record<HoldRole, string> = {
  start: "#c8ff1a",
  used: "#a78bfa",
  finish: "#ffd60a",
  off: "rgba(253,246,242,0.5)",
};

function holdFor(holds: Hold[], id: string | null | undefined): Hold | null {
  if (!id) return null;
  return holds.find((hold) => hold.id === id) ?? null;
}

export function Overlay({
  src,
  width,
  height,
  holds,
  activeCluster = null,
  moves = [],
  currentMove,
  cue,
  onTap,
}: Props) {
  const moveByHold = new Map(moves.map((move) => [move.hold_id, move]));
  const path = moves
    .map((move) => holdFor(holds, move.hold_id))
    .filter((hold): hold is Hold => hold !== null);

  function handlePointer(event: PointerEvent<SVGSVGElement>) {
    if (!onTap) return;
    const svg = event.currentTarget;
    const rect = svg.getBoundingClientRect();
    if (rect.width < 1 || rect.height < 1) return;
    const x = ((event.clientX - rect.left) / rect.width) * width;
    const y = ((event.clientY - rect.top) / rect.height) * height;
    const hit = holds.find((hold) => {
      const dx = hold.cx - x;
      const dy = hold.cy - y;
      return Math.hypot(dx, dy) <= Math.max(hold.radius, 22) * 1.4;
    });
    onTap(x, y, hit ?? null);
  }

  return (
    <div className="stage">
      <div className="stage__frame" style={{ aspectRatio: `${width} / ${height}` }}>
        <img src={src} alt="Gym wall" className="stage__photo" draggable={false} />
        <svg
          className="stage__overlay"
          viewBox={`0 0 ${width} ${height}`}
          preserveAspectRatio="none"
          onPointerUp={onTap ? handlePointer : undefined}
          role={onTap ? "application" : "img"}
          aria-label={onTap ? "Wall overlay" : "Numbered beta overlay"}
        >
          {path.length > 1 ? (
            <polyline
              points={path.map((hold) => `${hold.cx},${hold.cy}`).join(" ")}
              fill="none"
              stroke="rgba(200,255,26,0.42)"
              strokeWidth={Math.max(3, Math.min(width, height) * 0.008)}
              strokeLinejoin="round"
              strokeLinecap="round"
            />
          ) : null}
          {holds.map((hold) => {
            const dimmed =
              Boolean(activeCluster) &&
              hold.cluster_id !== activeCluster &&
              hold.cluster_id !== "manual";
            const move = moveByHold.get(hold.id);
            const isCurrent = Boolean(move && currentMove === move.index);
            const radius = Math.max(hold.radius, 12);
            if (dimmed) {
              return (
                <circle
                  key={hold.id}
                  cx={hold.cx}
                  cy={hold.cy}
                  r={radius}
                  fill="none"
                  stroke="rgba(253,246,242,0.22)"
                  strokeWidth={2}
                />
              );
            }
            return (
              <g key={hold.id}>
                <circle
                  cx={hold.cx}
                  cy={hold.cy}
                  r={radius}
                  fill={isCurrent ? "#c8ff1a" : "rgba(18,14,18,0.22)"}
                  stroke={isCurrent ? "#c8ff1a" : ROLE_STROKE[hold.role]}
                  strokeWidth={isCurrent ? 5 : hold.role === "off" ? 3 : 4}
                  strokeDasharray={hold.role === "off" && !move ? "6 5" : undefined}
                />
                {move ? (
                  <text
                    x={hold.cx}
                    y={hold.cy + radius * 0.28}
                    textAnchor="middle"
                    className="stage__num"
                    fontSize={Math.max(14, radius * 0.95)}
                    fill={isCurrent ? "#1a2200" : "#fdf6f2"}
                  >
                    {move.index}
                  </text>
                ) : null}
              </g>
            );
          })}
          {cue?.a ? <circle cx={cue.a[0]} cy={cue.a[1]} r={9} fill="#c8ff1a" /> : null}
          {cue?.b ? <circle cx={cue.b[0]} cy={cue.b[1]} r={9} fill="#c8ff1a" /> : null}
          {cue?.a && cue?.b ? (
            <line
              x1={cue.a[0]}
              y1={cue.a[1]}
              x2={cue.b[0]}
              y2={cue.b[1]}
              stroke="#c8ff1a"
              strokeWidth={4}
              strokeLinecap="round"
            />
          ) : null}
        </svg>
      </div>
    </div>
  );
}
