import React from 'react';

export function Badge({
  children,
  variant = 'neutral',
  size = 'md',
  className = '',
  icon: Icon,
  ...props
}) {
  const variantClasses = {
    botanical:
      'bg-[#EDF5EF]/90 dark:bg-botanical-900/70 text-[#174C35] dark:text-botanical-200 border-[#A8CDB4]/70 dark:border-botanical-700/60',
    primary:
      'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white border-transparent shadow-xs',
    sage:
      'bg-emerald-50/90 dark:bg-emerald-950/60 text-[#27834A] dark:text-emerald-300 border-[#A8CDB4]/80 dark:border-emerald-800/60',
    secondary:
      'bg-white/75 dark:bg-botanical-900/60 text-[#193529] dark:text-sage-200 border-[#A8CDB4]/60 dark:border-botanical-700/60 backdrop-blur-sm',
    warning:
      'bg-amber-50/90 dark:bg-amber-950/50 text-amber-800 dark:text-amber-300 border-amber-200/80 dark:border-amber-800/60',
    danger:
      'bg-rose-50/90 dark:bg-rose-950/50 text-rose-800 dark:text-rose-300 border-rose-200/80 dark:border-rose-800/60',
    info:
      'bg-sky-50/90 dark:bg-sky-950/50 text-sky-800 dark:text-sky-300 border-sky-200/80 dark:border-sky-800/60',
    neutral:
      'bg-[#EDF5EF]/60 dark:bg-botanical-900/50 text-[#718477] dark:text-sage-300 border-[#A8CDB4]/40 dark:border-botanical-800/60',
    dark: 'bg-[#174C35] text-white border-transparent',
  };

  const sizeClasses = {
    sm: 'text-[11px] px-2.5 py-0.5 gap-1 font-semibold',
    md: 'text-xs px-3 py-1 gap-1.5 font-semibold',
    lg: 'text-sm px-3.5 py-1.5 gap-1.5 font-semibold',
  };

  return (
    <span
      className={`inline-flex items-center rounded-full border backdrop-blur-xs ${
        variantClasses[variant] || variantClasses.neutral
      } ${sizeClasses[size] || sizeClasses.md} ${className}`}
      {...props}
    >
      {Icon && <Icon className="w-3 h-3 flex-shrink-0" />}
      <span>{children}</span>
    </span>
  );
}

export function StatusIndicator({ status = 'online', label, className = '' }) {
  const dotClasses = {
    online: 'bg-[#329B68] ring-[#A8CDB4]/50',
    offline: 'bg-rose-500 ring-rose-200',
    busy: 'bg-amber-500 ring-amber-200',
    idle: 'bg-[#718477] ring-stone-200',
  };

  return (
    <div className={`inline-flex items-center space-x-2 text-xs text-[#718477] dark:text-sage-300 ${className}`}>
      <span className={`w-2 h-2 rounded-full ring-4 ${dotClasses[status] || dotClasses.online}`} />
      {label && <span className="font-semibold text-[#193529] dark:text-botanical-100">{label}</span>}
    </div>
  );
}

export default Badge;
