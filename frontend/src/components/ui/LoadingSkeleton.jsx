import React from 'react';

export function LoadingSkeleton({ className = '', lines = 1, count }) {
  if (count && count > 1) {
    return (
      <div className={`grid grid-cols-1 md:grid-cols-2 gap-4 ${className}`}>
        {Array.from({ length: count }).map((_, i) => (
          <CardSkeleton key={i} />
        ))}
      </div>
    );
  }

  if (lines > 1) {
    return (
      <div className={`space-y-2.5 animate-pulse ${className}`}>
        {Array.from({ length: lines }).map((_, i) => (
          <div
            key={i}
            className={`h-4 bg-[#A8CDB4]/35 dark:bg-botanical-800/60 rounded-lg ${
              i === lines - 1 ? 'w-3/4' : 'w-full'
            }`}
          />
        ))}
      </div>
    );
  }

  return (
    <div className={`bg-[#A8CDB4]/35 dark:bg-botanical-800/60 rounded-lg animate-pulse ${className}`} />
  );
}

export function CardSkeleton() {
  return (
    <div className="glass-surface rounded-2xl p-5 space-y-4 animate-pulse">
      <div className="h-32 bg-[#EDF5EF] dark:bg-botanical-900/70 rounded-xl" />
      <div className="h-4 bg-[#A8CDB4]/40 dark:bg-botanical-800 rounded-lg w-2/3" />
      <div className="space-y-2">
        <div className="h-3 bg-[#EDF5EF] dark:bg-botanical-900/60 rounded w-full" />
        <div className="h-3 bg-[#EDF5EF] dark:bg-botanical-900/60 rounded w-4/5" />
      </div>
      <div className="pt-2 flex justify-between">
        <div className="h-5 bg-[#A8CDB4]/40 dark:bg-botanical-800 rounded-full w-20" />
        <div className="h-5 bg-[#A8CDB4]/30 dark:bg-botanical-800 rounded w-12" />
      </div>
    </div>
  );
}

export default LoadingSkeleton;
