import React from 'react';

export function PageHeader({
  title,
  description,
  badge,
  actions,
  action,
  breadcrumbs,
  className = '',
}) {
  const actionSlot = actions || action;

  return (
    <div className={`mb-6 sm:mb-8 ${className}`}>
      {breadcrumbs && (
        <nav className="flex items-center space-x-2 text-xs text-[#718477] dark:text-sage-300 mb-2 font-medium">
          {breadcrumbs}
        </nav>
      )}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#174C35] dark:text-white">
              {title}
            </h1>
            {badge && <div>{badge}</div>}
          </div>
          {description && (
            <p className="text-sm text-[#718477] dark:text-sage-300 mt-1.5 max-w-2xl leading-relaxed">
              {description}
            </p>
          )}
        </div>
        {actionSlot && (
          <div className="flex items-center space-x-3 flex-shrink-0">
            {actionSlot}
          </div>
        )}
      </div>
    </div>
  );
}

export default PageHeader;
