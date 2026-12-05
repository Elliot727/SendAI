export type HoldRole = "start" | "used" | "finish" | "off";
export type ReachAs = "ape_index" | "wingspan";
export type Step = "capture" | "reading" | "colour" | "confirm" | "body" | "beta";

export type Hold = {
  id: string;
  cx: number;
  cy: number;
  radius: number;
  /** OpenCV HSV hue in [0, 179]; clustering is circular in that space. */
  hue: number;
  cluster_id: string;
  bbox: [number, number, number, number];
  contour: [number, number][];
  role: HoldRole;
};

export type Cluster = {
  id: string;
  /** OpenCV HSV hue in [0, 179]; clustering is circular in that space. */
  hue: number;
  rgb: [number, number, number];
  hold_ids: string[];
  hold_count: number;
};

export type DetectResponse = {
  holds: Omit<Hold, "role">[];
  clusters: Cluster[];
  image_width: number;
  image_height: number;
  /** Base64 JPEG of the working-space bitmap hold coordinates live in. */
  preview_jpeg: string;
};

export type Move = {
  index: number;
  hold_id: string;
  limb: string;
  style: string;
  grip: string;
  from_hold_id: string | null;
  distance_cm: number;
  copy: string;
};

export type PlanResponse = {
  moves: Move[];
  start_hold_ids: string[];
  finish_hold_id: string | null;
  used_hold_ids: string[];
  scale: {
    cm_per_px: number;
    source: "cue" | "hold_width";
    cue_a: [number, number] | null;
    cue_b: [number, number] | null;
    cue_length_cm: number | null;
  };
  envelope: {
    height_cm: number;
    wingspan_cm: number;
    max_reach_cm: number;
    comfortable_reach_cm: number;
    grade: string;
    grade_factor: number;
  };
};

export const FONT_GRADES = [
  "4",
  "4+",
  "5",
  "5+",
  "6A",
  "6A+",
  "6B",
  "6B+",
  "6C",
  "6C+",
  "7A",
  "7A+",
  "7B",
  "7B+",
  "7C",
  "7C+",
  "8A",
  "8A+",
  "8B",
  "8B+",
] as const;
