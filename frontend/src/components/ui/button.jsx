import { Slot } from "@radix-ui/react-slot";
import { cva } from "class-variance-authority";
import { twMerge } from "tailwind-merge";
const variants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg font-semibold transition-colors disabled:opacity-50 disabled:pointer-events-none",
  {
    variants: {
      variant: {
        default: "bg-cyan-300 text-slate-950 hover:bg-cyan-200",
        outline: "border border-slate-700 bg-slate-800/50 hover:bg-slate-700",
        ghost: "hover:bg-slate-800",
      },
    },
    defaultVariants: { variant: "default" },
  },
);
export function Button({ asChild, variant, className, ...props }) {
  const Tag = asChild ? Slot : "button";
  return (
    <Tag
      className={twMerge(
        variants({ variant }),
        "px-4 py-2.5 text-sm",
        className,
      )}
      {...props}
    />
  );
}
