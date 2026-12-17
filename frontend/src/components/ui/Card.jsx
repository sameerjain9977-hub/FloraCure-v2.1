import React from 'react';

export function Card({ children, className = '', hover = false, variant = 'glass', ...props }) {
  const variantStyles = {
    glass: 'glass-surface',
    elevated: 'glass-surface-strong',
    emerald: 'glass-tint-emerald',
    solid: 'bg-white dark:bg-botanical-950 border border-[#A8CDB4]/40 dark:border-botanical-800 shadow-subtle',
  };

  return (
    <div
      className={`rounded-2xl ${variantStyles[variant] || variantStyles.glass} ${
        hover
          ? 'hover:shadow-glass-hover hover:-translate-y-0.5 hover:border-[#329B68]/40 dark:hover:border-botanical-500/40 transition-all duration-300'
          : 'transition-colors duration-200'
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}

export function CardHeader({ children, className = '', ...props }) {
  return (
    <div className={`p-5 sm:p-6 pb-3 ${className}`} {...props}>
      {children}
    </div>
  );
}

export function CardTitle({ children, className = '', ...props }) {
  return (
    <h3
      className={`text-base sm:text-lg font-bold text-[#193529] dark:text-botanical-50 tracking-tight ${className}`}
      {...props}
    >
      {children}
    </h3>
  );
}

export function CardDescription({ children, className = '', ...props }) {
  return (
    <p
      className={`text-xs sm:text-sm text-[#718477] dark:text-sage-300/90 mt-1 leading-relaxed ${className}`}
      {...props}
    >
      {children}
    </p>
  );
}

export function CardContent({ children, className = '', ...props }) {
  return (
    <div className={`p-5 sm:p-6 pt-2 ${className}`} {...props}>
      {children}
    </div>
  );
}

export function CardFooter({ children, className = '', ...props }) {
  return (
    <div
      className={`p-5 sm:p-6 pt-3 border-t border-[#174C35]/10 dark:border-botanical-800/60 flex items-center justify-between mt-2 ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}

export function StatCard({ icon: Icon, label, value, hint, tone = 'emerald', className = '' }) {
  const toneClasses = {
    emerald: 'bg-[#EDF5EF] dark:bg-botanical-900/80 text-[#27834A] dark:text-botanical-300 border-[#A8CDB4]/50 dark:border-botanical-700/60',
    forest: 'bg-[#174C35] text-white border-transparent shadow-sm',
    amber: 'bg-amber-50/90 dark:bg-amber-950/50 text-amber-700 dark:text-amber-300 border-amber-200/70 dark:border-amber-800/50',
    rose: 'bg-rose-50/90 dark:bg-rose-950/50 text-rose-700 dark:text-rose-300 border-rose-200/70 dark:border-rose-800/50',
    sky: 'bg-sky-50/90 dark:bg-sky-950/50 text-sky-700 dark:text-sky-300 border-sky-200/70 dark:border-sky-800/50',
  };

  return (
    <Card hover className={`p-4 sm:p-5 ${className}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold text-[#718477] dark:text-sage-300 truncate">{label}</p>
          <p className="text-2xl font-extrabold text-[#193529] dark:text-white tracking-tight mt-1">
            {value}
          </p>
          {hint && (
            <p className="text-[11px] font-medium text-[#27834A] dark:text-botanical-300 mt-1 truncate">
              {hint}
            </p>
          )}
        </div>
        {Icon && (
          <div className={`w-11 h-11 rounded-xl border flex items-center justify-center flex-shrink-0 ${toneClasses[tone] || toneClasses.emerald}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
    </Card>
  );
}

export default Card;
