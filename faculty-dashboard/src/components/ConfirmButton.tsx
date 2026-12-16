import type { ButtonHTMLAttributes } from 'react'

export function ConfirmButton({ message, onConfirm, children, ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { message: string; onConfirm: () => void }) {
  return (
    <button
      {...props}
      onClick={() => {
        if (window.confirm(message)) onConfirm()
      }}
    >
      {children}
    </button>
  )
}
