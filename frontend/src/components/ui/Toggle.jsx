import React, { useId } from 'react';

export function Toggle({
  checked,
  onChange,
  label,
  description,
  disabled = false,
  id,
}) {
  const generatedId = useId();
  const toggleId = id || generatedId;

  return (
    <div className="flex items-center justify-between py-3">
      <div className="flex flex-col pr-4">
        {label && (
          <label
            htmlFor={toggleId}
            className="text-sm font-semibold text-[#193529] dark:text-botanical-50 cursor-pointer select-none"
          >
            {label}
          </label>
        )}
        {description && (
          <span className="text-xs text-[#718477] dark:text-sage-300 leading-normal mt-0.5">
            {description}
          </span>
        )}
      </div>
      <button
        type="button"
        id={toggleId}
        role="switch"
        aria-checked={checked}
        disabled={disabled}
        onClick={() => !disabled && onChange(!checked)}
        className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus-visible:ring-2 focus-visible:ring-[#329B68] focus-visible:ring-offset-2 ${
          checked
            ? 'bg-gradient-to-r from-[#27834A] to-[#329B68]'
            : 'bg-[#A8CDB4]/55 dark:bg-botanical-800'
        } ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
      >
        <span
          className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow-sm ring-0 transition duration-200 ease-in-out ${
            checked ? 'translate-x-5' : 'translate-x-0'
          }`}
        />
      </button>
    </div>
  );
}

export default Toggle;
