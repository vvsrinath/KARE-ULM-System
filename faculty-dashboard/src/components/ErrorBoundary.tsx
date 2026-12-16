import { Component } from 'react'
import type { ReactNode } from 'react'

type Props = { children: ReactNode }
type State = { failed: boolean }

/** Prevents a blank screen: any unexpected UI error shows a friendly
 * recovery card instead. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { failed: false }

  static getDerivedStateFromError(): State {
    return { failed: true }
  }

  override componentDidCatch(): void {
    // Details stay in the browser console for the administrator.
    console.error('KARE ULM dashboard hit an unexpected error')
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#eef1f6] p-4">
        <div className="w-full max-w-md rounded-3xl border border-slate-200 bg-white p-8 text-center shadow-sm">
          <img src="/kare-logo.png" alt="KARE logo" className="mx-auto mb-4 block h-auto w-full max-w-[240px] object-contain" />
          <h1 className="text-lg font-semibold text-slate-900">Something went wrong</h1>
          <p className="mt-2 text-sm text-slate-600">
            The dashboard ran into a problem. Reloading usually fixes it. Your laboratory data is safe on this PC.
          </p>
          <div className="mt-5 flex justify-center gap-2">
            <button
              className="rounded-lg bg-brand-900 px-4 py-2 text-sm font-medium text-white"
              onClick={() => window.location.reload()}
            >
              Reload
            </button>
            <button
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700"
              onClick={() => window.location.replace('/login')}
            >
              Go to sign in
            </button>
          </div>
        </div>
      </div>
    )
  }
}
