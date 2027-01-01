import * as Accordion from "@radix-ui/react-accordion"
import * as Select from "@radix-ui/react-select"
import { Check, ChevronDown } from "lucide-react"
import type { ReactNode } from "react"

export { Button } from "./ui/button"

export function SessionSelect({ id, value, options, onChange }: {
  id: string
  value: string
  options: { id: string; label: string }[]
  onChange: (value: string) => void
}) {
  return (
    <Select.Root value={value} onValueChange={onChange}>
      <Select.Trigger id={id} className="session-trigger">
        <Select.Value placeholder="Select an interview" />
        <Select.Icon asChild><ChevronDown size={16} className="text-muted" /></Select.Icon>
      </Select.Trigger>
      <Select.Portal>
        <Select.Content position="popper" sideOffset={6} className="session-menu">
          <Select.Viewport>
            {options.map((option) => (
              <Select.Item key={option.id} value={option.id} className="session-option">
                <Select.ItemText>{option.label}</Select.ItemText>
                <Select.ItemIndicator><Check size={15} /></Select.ItemIndicator>
              </Select.Item>
            ))}
          </Select.Viewport>
        </Select.Content>
      </Select.Portal>
    </Select.Root>
  )
}

export const EvidenceAccordion = Accordion.Root

export function EvidenceItem({ value, icon, label, children }: {
  value: string; icon: ReactNode; label: string; children: ReactNode
}) {
  return (
    <Accordion.Item value={value} className="evidence-item">
      <Accordion.Header asChild>
        <h3>
          <Accordion.Trigger className="evidence-trigger">
            <span className="evidence-icon">{icon}</span>
            <span className="grow text-left">{label}</span>
            <ChevronDown size={15} className="evidence-chevron" />
          </Accordion.Trigger>
        </h3>
      </Accordion.Header>
      <Accordion.Content className="evidence-content">{children}</Accordion.Content>
    </Accordion.Item>
  )
}
