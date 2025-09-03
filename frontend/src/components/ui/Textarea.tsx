import { forwardRef } from "react";
export const Textarea = forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  function Textarea(props, ref) {
    return <textarea ref={ref} className={`textarea ${props.className ?? ""}`} {...props} />;
  }
);
