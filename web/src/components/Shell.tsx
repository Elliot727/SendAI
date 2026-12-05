import type { ReactNode } from "react";

type Props = {
  step: string;
  children: ReactNode;
};

export function Shell({ step, children }: Props) {
  return (
    <div className="app">
      <header className="mast">
        <p className="mast__mark">SendAI</p>
        <p className="mast__step">{step}</p>
      </header>
      {children}
    </div>
  );
}

type ButtonProps = {
  children: ReactNode;
  onClick?: () => void;
  type?: "button" | "submit";
  variant?: "primary" | "ghost" | "mode";
  active?: boolean;
  disabled?: boolean;
  className?: string;
};

export function Button({
  children,
  onClick,
  type = "button",
  variant = "primary",
  active = false,
  disabled = false,
  className = "",
}: ButtonProps) {
  const kind = variant === "mode" ? (active ? "btn btn--mode is-on" : "btn btn--mode") : `btn btn--${variant}`;
  return (
    <button type={type} className={`${kind} ${className}`.trim()} onClick={onClick} disabled={disabled}>
      {children}
    </button>
  );
}
