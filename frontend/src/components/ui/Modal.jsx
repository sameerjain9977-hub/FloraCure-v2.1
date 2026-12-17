import React, { useEffect } from 'react';
import { X } from 'lucide-react';
import { Button } from './Button';

export function Modal({
  isOpen,
  onClose,
  title,
  description,
  children,
  maxWidth = 'max-w-md',
}) {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 overflow-y-auto">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-[#0D2B1E]/45 backdrop-blur-sm transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Modal Dialog */}
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
        className={`relative glass-surface-strong rounded-3xl w-full ${maxWidth} overflow-hidden z-10 transition-all my-auto max-h-[90vh] flex flex-col`}
      >
        <div className="p-5 sm:p-6 pb-4 flex items-start justify-between border-b border-[#174C35]/10 dark:border-botanical-800/70 flex-shrink-0">
          <div>
            <h3 id="modal-title" className="text-lg font-bold text-[#174C35] dark:text-white tracking-tight">
              {title}
            </h3>
            {description && (
              <p className="text-xs text-[#718477] dark:text-sage-300 mt-1">{description}</p>
            )}
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-xl text-[#718477] hover:text-[#174C35] dark:hover:text-white hover:bg-[#EDF5EF] dark:hover:bg-botanical-900 transition-colors"
            aria-label="Close dialog"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 sm:p-6 overflow-y-auto botanical-scroll">{children}</div>
      </div>
    </div>
  );
}

export function ConfirmationDialog({
  isOpen,
  onClose,
  onConfirm,
  title,
  message,
  confirmText = 'Confirm',
  cancelText = 'Cancel',
  danger = false,
  variant,
}) {
  const isDanger = danger || variant === 'danger';

  return (
    <Modal isOpen={isOpen} onClose={onClose} title={title}>
      <p className="text-sm text-[#193529]/85 dark:text-sage-200 mb-6 leading-relaxed">{message}</p>
      <div className="flex items-center justify-end space-x-3">
        <Button variant="outline" size="sm" onClick={onClose}>
          {cancelText}
        </Button>
        <Button
          variant={isDanger ? 'danger' : 'primary'}
          size="sm"
          onClick={() => {
            onConfirm();
            onClose();
          }}
        >
          {confirmText}
        </Button>
      </div>
    </Modal>
  );
}

export default Modal;
