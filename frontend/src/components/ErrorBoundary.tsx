import { Component, type ErrorInfo, type ReactNode } from "react";

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = {
    hasError: false,
    message: "",
  };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      message: error.message || "An unexpected error occurred",
    };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("Unhandled UI error:", error, info.componentStack);
  }

  private handleReset = (): void => {
    this.setState({ hasError: false, message: "" });
    window.location.assign("/chat");
  };

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-slate-950 px-4 text-slate-100">
          <div className="w-full max-w-md rounded-xl border border-red-500/30 bg-slate-900/80 p-6 text-center">
            <p className="text-sm font-medium uppercase tracking-wide text-red-400">
              Something went wrong
            </p>
            <h1 className="mt-2 text-xl font-semibold">Application error</h1>
            <p className="mt-3 text-sm text-slate-400">{this.state.message}</p>
            <button
              type="button"
              onClick={this.handleReset}
              className="mt-6 rounded-lg bg-sky-500 px-4 py-2 text-sm font-medium text-white hover:bg-sky-400"
            >
              Return to workspace
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
