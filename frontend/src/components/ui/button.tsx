// Adapted from shadcn/ui's New York v4 Button (MIT). See THIRD_PARTY_NOTICES.md.
import type { ComponentProps } from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"
import { clsx } from "clsx"
import { twMerge } from "tailwind-merge"

const buttonVariants = cva(
  "inline-flex min-h-10 cursor-pointer items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold disabled:cursor-not-allowed disabled:opacity-50 [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        default: "bg-primary text-white hover:bg-primary-hover",
        outline: "border border-line bg-white text-ink hover:bg-paper",
        ghost: "px-1.5 text-primary hover:underline underline-offset-4",
      },
    },
    defaultVariants: { variant: "default" },
  },
)

export function Button({
  className, variant = "default", asChild = false, type = "button", ...props
}: ComponentProps<"button"> & VariantProps<typeof buttonVariants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot : "button"
  return (
    <Comp
      data-slot="button"
      data-variant={variant}
      type={asChild ? undefined : type}
      className={twMerge(clsx(buttonVariants({ variant, className })))}
      {...props}
    />
  )
}
