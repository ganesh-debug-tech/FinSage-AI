export default function LoadingScreen({ label = "Loading…" }) {
  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center gap-3">
      <span className="h-8 w-8 animate-spin rounded-full border-2 border-brand-500/30 border-t-brand-400" />
      <p className="text-sm text-slate-400">{label}</p>
    </div>
  );
}
