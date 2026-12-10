import { useId, type InputHTMLAttributes, type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";
import { cn } from "./cn";

const control =
  "w-full rounded-buttons border border-forest-ink bg-cream-paper px-3 py-2 text-body-sm placeholder:text-pencil-gray";

function Wrap({ id, label, error, hint, children }: { id: string; label: string; error?: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-caption font-medium">
        {label}
      </label>
      {children}
      {hint && !error && <p id={`${id}-desc`} className="text-[12px]">{hint}</p>}
      {error && (
        <p id={`${id}-desc`} className="text-[12px] text-terracotta">
          {error}
        </p>
      )}
    </div>
  );
}

type Common = { label: string; error?: string; hint?: string };

export function TextField({ label, error, hint, ...rest }: Common & Omit<InputHTMLAttributes<HTMLInputElement>, "className">) {
  const id = useId();
  return (
    <Wrap id={id} label={label} error={error} hint={hint}>
      <input id={id} {...rest} aria-invalid={error ? true : undefined} aria-describedby={error || hint ? `${id}-desc` : undefined} className={cn(control, error && "border-terracotta")} />
    </Wrap>
  );
}

export function TextAreaField({ label, error, hint, ...rest }: Common & Omit<TextareaHTMLAttributes<HTMLTextAreaElement>, "className">) {
  const id = useId();
  return (
    <Wrap id={id} label={label} error={error} hint={hint}>
      <textarea id={id} {...rest} aria-invalid={error ? true : undefined} aria-describedby={error || hint ? `${id}-desc` : undefined} className={cn(control, "min-h-24", error && "border-terracotta")} />
    </Wrap>
  );
}

export function SelectField({ label, error, hint, options, ...rest }: Common & { options: [string, string][] } & Omit<SelectHTMLAttributes<HTMLSelectElement>, "className">) {
  const id = useId();
  return (
    <Wrap id={id} label={label} error={error} hint={hint}>
      <select id={id} {...rest} aria-invalid={error ? true : undefined} aria-describedby={error || hint ? `${id}-desc` : undefined} className={cn(control, error && "border-terracotta")}>
        {options.map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    </Wrap>
  );
}
