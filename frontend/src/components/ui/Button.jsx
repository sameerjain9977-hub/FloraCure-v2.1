import React from 'react';
import { Loader2 } from 'lucide-react';

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  disabled = false,
  loading = false,
  onClick,
  type = 'button',
  icon: Icon,
  iconPosition = 'left',
  ...props
}) {
  const isDisabled = disabled || loading;

  const baseClasses =
    'inline-flex items-center justify-center font-semibold rounded-xl transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#329B68] focus-visible:ring-offset-2 disabled:opacity-55 disabled:cursor-not-allowed select-none active:scale-[0.98]';

  const variantClasses = {
    primary:
      'bg-gradient-to-br from-[#174C35] to-[#27834A] hover:from-[#1B5A37] hover:to-[#329B68] text-white shadow-botanical hover:shadow-glow-emerald',
    secondary:
      'bg-[#329B68] hover:bg-[#27834A] text-white shadow-sm hover:shadow-glow-emerald',
    glass:
      'glass-surface hover:bg-white/90 dark:hover:bg-botanical-900/80 text-[#174C35] dark:text-botanical-100 hover:shadow-glass-hover',
    'hero-glass':
      'bg-[#0D2B1E]/40 hover:bg-[#0D2B1E]/60 text-white border border-white/35 hover:border-white/55 backdrop-blur-md shadow-sm',
    outline:
      'border border-[#A8CDB4]/70 dark:border-botanical-700/70 bg-white/75 dark:bg-botanical-950/60 backdrop-blur-md hover:border-[#27834A] hover:bg-[#EDF5EF]/90 dark:hover:bg-botanical-900/70 text-[#193529] dark:text-botanical-100 hover:text-[#174C35] shadow-subtle',
    ghost:
      'text-[#718477] dark:text-sage-300 hover:text-[#174C35] dark:hover:text-white hover:bg-[#EDF5EF]/80 dark:hover:bg-botanical-900/60',
    danger:
      'bg-gradient-to-br from-rose-600 to-rose-700 hover:from-rose-700 hover:to-rose-800 text-white shadow-sm',
  };

  const sizeClasses = {
    sm: 'text-xs px-3.5 py-1.5 gap-1.5',
    md: 'text-sm px-4 py-2.5 gap-2',
    lg: 'text-sm sm:text-base px-5 py-3 gap-2.5',
  };

  const iconSize = size === 'sm' ? 'w-3.5 h-3.5' : size === 'lg' ? 'w-5 h-5' : 'w-4 h-4';

  return (
    <button
      type={type}
      disabled={isDisabled}
      onClick={onClick}
      className={`${baseClasses} ${variantClasses[variant] || variantClasses.primary} ${sizeClasses[size] || sizeClasses.md} ${className}`}
      {...props}
    >
      {loading ? (
        <Loader2 className={`${iconSize} animate-spin`} />
      ) : (
        Icon && iconPosition === 'left' && <Icon className={iconSize} />
      )}
      {children && <span>{children}</span>}
      {!loading && Icon && iconPosition === 'right' && <Icon className={iconSize} />}
    </button>
  );
}

export function IconButton({
  icon: Icon,
  label,
  variant = 'ghost',
  size = 'md',
  className = '',
  disabled = false,
  onClick,
  type = 'button',
  ...props
}) {
  const sizeClasses = {
    sm: 'p-1.5 rounded-lg',
    md: 'p-2 rounded-xl',
    lg: 'p-2.5 rounded-xl',
  };

  const iconSizes = {
    sm: 'w-4 h-4',
    md: 'w-5 h-5',
    lg: 'w-6 h-6',
  };

  const variantClasses = {
    primary: 'bg-gradient-to-br from-[#174C35] to-[#27834A] text-white shadow-sm hover:shadow-glow-emerald',
    outline: 'glass-surface text-[#193529] dark:text-botanical-100 hover:bg-white/90',
    ghost: 'text-[#718477] dark:text-sage-300 hover:text-[#174C35] dark:hover:text-white hover:bg-[#EDF5EF]/80 dark:hover:bg-botanical-900/60',
  };

  return (
    <button
      type={type}
      aria-label={label}
      title={label}
      disabled={disabled}
      onClick={onClick}
      className={`inline-flex items-center justify-center transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#329B68] disabled:opacity-50 ${variantClasses[variant] || variantClasses.ghost} ${sizeClasses[size]} ${className}`}
      {...props}
    >
      <Icon className={iconSizes[size]} />
    </button>
  );
}

export default Button;
