import type { DetectResponse, Hold, PlanResponse, ReachAs } from "./types";

async function readError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) {
      return body.detail.map((item) => JSON.stringify(item)).join(" ");
    }
  } catch {
    /* fall through */
  }
  return response.statusText || "Request failed.";
}

export async function detectWall(file: File): Promise<DetectResponse> {
  const data = new FormData();
  data.append("file", file);
  const response = await fetch("/api/detect", { method: "POST", body: data });
  if (!response.ok) throw new Error(await readError(response));
  return (await response.json()) as DetectResponse;
}

export async function planBeta(input: {
  holds: Hold[];
  height_cm: number;
  grade: string;
  ape_index_cm: number | null;
  wingspan_cm: number | null;
  reach_as: ReachAs;
  cue_a: [number, number] | null;
  cue_b: [number, number] | null;
  cue_length_cm: number | null;
}): Promise<PlanResponse> {
  const response = await fetch("/api/plan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      holds: input.holds,
      climber: {
        height_cm: input.height_cm,
        grade: input.grade,
        ape_index_cm: input.ape_index_cm,
        wingspan_cm: input.wingspan_cm,
        reach_as: input.reach_as,
      },
      scale: {
        cue_a: input.cue_a,
        cue_b: input.cue_b,
        cue_length_cm: input.cue_length_cm,
      },
    }),
  });
  if (!response.ok) throw new Error(await readError(response));
  return (await response.json()) as PlanResponse;
}
