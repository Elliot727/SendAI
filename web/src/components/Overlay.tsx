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
  off: "transparent",
};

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

  function handlePointer(event: PointerEvent<SVGSVGElement>) {
    if (!onTap) return;
    const svg = event.currentTarget;
    const rect = svg.getBoundingClientRect();
    const x = ((event.clientX - rect.left) / rect.width) * width;
    const y = ((event.clientY - rect.top) / rect.height) * height;
    const hit = holds.find((hold) => {
      const dx = hold.cx - x;
      const dy = hold.cy - y;
      return Math.hypot(dx, dy) <= Math.max(hold.radius, 18) * 1.35;
    });
    onTap(x, y, hit ?? null);
  }

  return (
    <div className="stage">
      <div className="stage__frame" style={{ aspectRatio: `${width} / ${height}` }}>
        <img src={src} alt="Gym wall" className="stage__photo" />
        <svg
          className="stage__overlay"
          viewBox={`0 0 ${width} ${height}`}
          onPointerUp={onTap ? handlePointer : undefined}
          role={onTap ? "application" : "img"}
        >
          {holds.map((hold) => {
            if (activeCluster && hold.cluster_id !== activeCluster && hold.cluster_id !== "manual") {
              return (
                <circle
                  key={hold.id}
                  cx={hold.cx}
                  cy={hold.cy}
                  r={Math.max(hold.radius, 10)}
                  fill="none"
                  stroke="rgba(253,246,242,0.22)"
                  strokeWidth={2}
                />
              );
            }
            const move = moveByHold.get(hold.id);
            const isCurrent = move && currentMove === move.index;
            const stroke = ROLE_STROKE[hold.role];
            if (hold.role === "off" && !move) {
              return null;
            }
            return (
              <g key={hold.id}>
                <circle
                  cx={hold.cx}
                  cy={hold.cy}
                  r={Math.max(hold.radius, 12)}
                  fill={isCurrent ? "#c8ff1a" : "rgba(18,14,18,0.15)"}
                  stroke={isCurrent ? "#c8ff1a" : stroke}
                  strokeWidth={isCurrent ? 5 : 4}
                />
                {move ? (
                  <text
                    x={hold.cx}
                    y={hold.cy + 6}
                    textAnchor="middle"
                    className="stage__num"
                    fill={isCurrent ? "#1a2200" : "#fdf6f2"}
                  >
                    {move.index}
                  </text>
                ) : null}
              </g>
            );
          })}
          {cue?.a ? <circle cx={cue.a[0]} cy={cue.a[1]} r={8} fill="#c8ff1a" /> : null}
          {cue?.b ? <circle cx={cue.b[0]} cy={cue.b[1]} r={8} fill="#c8ff1a" /> : null}
          {cue?.a && cue?.b ? (
            <line
              x1={cue.a[0]}
              y1={cue.a[1]}
              x2={cue.b[0]}
              y2={cue.b[1]}
              stroke="#c8ff1a"
              strokeWidth={3}
            />
          ) : null}
        </svg>
      </div>
    </div>
  );
}
