import { Button } from "../components/Shell";
import { Overlay } from "../components/Overlay";
import type { Cluster, Hold } from "../types";

type Props = {
  src: string;
  width: number;
  height: number;
  holds: Hold[];
  clusters: Cluster[];
  selected: string;
  onSelect: (id: string) => void;
  onContinue: () => void;
};

function rgb(cluster: Cluster): string {
  const [r, g, b] = cluster.rgb;
  return `rgb(${r}, ${g}, ${b})`;
}

export function Colour({ src, width, height, holds, clusters, selected, onSelect, onContinue }: Props) {
  const empty = clusters.length === 0;

  return (
    <main className="panel">
      <Overlay src={src} width={width} height={height} holds={holds} activeCluster={selected || null} />
      <p className="kicker">Which colour is the problem?</p>
      {empty ? (
        <p className="hint">No colour clusters on this wall. Continue and mark holds yourself.</p>
      ) : (
        <div className="cluster-row">
          {clusters.map((cluster) => (
            <button
              key={cluster.id}
              type="button"
              className={cluster.id === selected ? "cluster is-on" : "cluster"}
              style={{ borderColor: rgb(cluster) }}
              onClick={() => onSelect(cluster.id)}
            >
              {cluster.hold_count} holds
            </button>
          ))}
        </div>
      )}
      <Button onClick={onContinue} disabled={!empty && !selected}>
        Confirm holds next
      </Button>
    </main>
  );
}
