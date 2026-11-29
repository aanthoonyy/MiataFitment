export function GarageCard({ children }: { children: React.ReactNode }) {
  return (
    <div className="w-full rounded-2xl border border-white/90 bg-white/70 p-4 shadow-[0_2px_8px_-2px_rgba(19,64,95,0.15)]">
      {children}
    </div>
  );
}
