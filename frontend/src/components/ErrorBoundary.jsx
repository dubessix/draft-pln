import React from 'react';

/**
 * ErrorBoundary — one crashing widget or panel must NEVER black out the whole
 * app again (that was the "everything went black" bug). It renders an honest
 * error card with a retry, keeping the rest of the dashboard alive.
 */
class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    // Surface for debugging without crashing the tree.
    console.error('Panel crashed:', error, info?.componentStack || '');
  }

  handleRetry = () => {
    this.setState({ error: null });
  };

  render() {
    const { children, label = 'Panel' } = this.props;
    if (this.state.error) {
      return (
        <div
          role="alert"
          className="flex h-full min-h-24 flex-col items-start justify-center gap-2 rounded-lg border border-rose-400/25 bg-rose-500/[0.06] p-4 font-mono"
          data-testid="panel-error"
        >
          <span className="text-[10px] font-bold uppercase tracking-widest text-rose-300">
            {label} hit a snag
          </span>
          <p className="break-words text-[10px] leading-relaxed text-white/60">
            {String(this.state.error?.message || this.state.error)}
          </p>
          <button
            type="button"
            onClick={this.handleRetry}
            className="rounded-md border border-rose-400/30 bg-rose-400/10 px-2.5 py-1 text-[9px] uppercase tracking-widest text-rose-200 transition hover:bg-rose-400/20"
          >
            Try again
          </button>
        </div>
      );
    }
    return children;
  }
}

export default ErrorBoundary;
