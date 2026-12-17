import React from 'react';
import { Button } from './Button';

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  actionText,
  onAction,
  actionIcon,
  className = '',
  secondaryAction,
}) {
  return (
    <div
      className={`text-center py-10 px-6 rounded-2xl border border-dashed border-[#A8CDB4]/80 dark:border-botanical-700/60 bg-[#EDF5EF]/55 dark:bg-botanical-900/40 backdrop-blur-md max-w-md mx-auto ${className}`}
    >
      {Icon && (
        <div className="mx-auto w-14 h-14 rounded-2xl bg-white/90 dark:bg-botanical-950/80 border border-[#A8CDB4]/60 dark:border-botanical-700 flex items-center justify-center text-[#27834A] dark:text-botanical-300 mb-4 shadow-subtle">
          <Icon className="w-6 h-6" />
        </div>
      )}
      <h3 className="text-base font-bold text-[#193529] dark:text-white mb-1.5">{title}</h3>
      <p className="text-xs sm:text-sm text-[#718477] dark:text-sage-300 mb-6 max-w-sm mx-auto leading-relaxed">
        {description}
      </p>
      <div className="flex flex-wrap items-center justify-center gap-3">
        {action}
        {!action && actionText && (
          <Button onClick={onAction} icon={actionIcon} size="sm">
            {actionText}
          </Button>
        )}
        {secondaryAction}
      </div>
    </div>
  );
}

export default EmptyState;
