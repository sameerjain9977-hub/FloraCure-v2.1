import React, { useId } from 'react';

export function Input({
  label,
  error,
  helperText,
  icon: Icon,
  className = '',
  id,
  ...props
}) {
  const generatedId = useId();
  const inputId = id || generatedId;

  return (
    <div className="w-full">
      {label && (
        <label
          htmlFor={inputId}
          className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5 tracking-wide"
        >
          {label}
        </label>
      )}
      <div className="relative rounded-xl">
        {Icon && (
          <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[#718477] dark:text-sage-400">
            <Icon className="w-4 h-4" />
          </div>
        )}
        <input
          id={inputId}
          className={`block w-full rounded-xl border text-sm transition-all duration-200 backdrop-blur-md ${
            Icon ? 'pl-10' : 'pl-3.5'
          } pr-3.5 py-2.5 bg-white/80 dark:bg-botanical-950/70 placeholder-[#718477]/70 dark:placeholder-sage-400/60 focus:outline-none ${
            error
              ? 'border-rose-400 text-rose-900 dark:text-rose-200 focus:ring-2 focus:ring-rose-400/50 focus:border-rose-500'
              : 'border-[#A8CDB4]/70 dark:border-botanical-700/70 text-[#193529] dark:text-botanical-50 focus:bg-white dark:focus:bg-botanical-950 focus:ring-2 focus:ring-[#329B68]/35 focus:border-[#27834A]'
          } ${className}`}
          {...props}
        />
      </div>
      {error && <p className="mt-1 text-xs text-rose-600 dark:text-rose-400 font-medium">{error}</p>}
      {helperText && !error && (
        <p className="mt-1 text-xs text-[#718477] dark:text-sage-400">{helperText}</p>
      )}
    </div>
  );
}

export function Select({
  label,
  options = [],
  value,
  onChange,
  error,
  helperText,
  className = '',
  id,
  ...props
}) {
  const generatedId = useId();
  const selectId = id || generatedId;

  return (
    <div className="w-full">
      {label && (
        <label
          htmlFor={selectId}
          className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5 tracking-wide"
        >
          {label}
        </label>
      )}
      <select
        id={selectId}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className={`block w-full rounded-xl border border-[#A8CDB4]/70 dark:border-botanical-700/70 bg-white/80 dark:bg-botanical-950/70 backdrop-blur-md text-[#193529] dark:text-botanical-50 text-sm py-2.5 px-3.5 focus:outline-none focus:bg-white dark:focus:bg-botanical-950 focus:ring-2 focus:ring-[#329B68]/35 focus:border-[#27834A] transition-all duration-200 ${className}`}
        {...props}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {error && <p className="mt-1 text-xs text-rose-600 dark:text-rose-400 font-medium">{error}</p>}
      {helperText && !error && (
        <p className="mt-1 text-xs text-[#718477] dark:text-sage-400">{helperText}</p>
      )}
    </div>
  );
}

export default Input;
