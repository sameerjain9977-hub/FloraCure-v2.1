import React, { useState } from 'react';
import { Upload, X, CheckCircle2, AlertCircle, Loader2, Sprout } from 'lucide-react';
import Button from '../ui/Button';
import Input from '../ui/Input';
import { submitHerbSpecimen } from '../../services/submissions';

export default function HerbSubmissionModal({ isOpen, onClose, onSuccess }) {
  const [proposedName, setProposedName] = useState('');
  const [scientificName, setScientificName] = useState('');
  const [userNotes, setUserNotes] = useState('');
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  if (!isOpen) return null;

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (selected) {
      if (selected.size > 5 * 1024 * 1024) {
        setError('Image file size exceeds maximum 5 MB limit');
        return;
      }
      setFile(selected);
      setPreviewUrl(URL.createObjectURL(selected));
      setError('');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!proposedName.trim()) {
      setError('Please provide a proposed common name');
      return;
    }
    if (!file) {
      setError('Please attach a plant photograph');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const formData = new FormData();
      formData.append('proposed_name', proposedName.trim());
      if (scientificName.trim()) formData.append('scientific_name', scientificName.trim());
      if (userNotes.trim()) formData.append('user_notes', userNotes.trim());
      formData.append('image', file);

      await submitHerbSpecimen(formData);
      setSuccess(true);
      setTimeout(() => {
        setSuccess(false);
        setProposedName('');
        setScientificName('');
        setUserNotes('');
        setFile(null);
        setPreviewUrl('');
        onClose();
        if (onSuccess) onSuccess();
      }, 1500);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit specimen. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#0D2B1E]/45 backdrop-blur-sm overflow-y-auto">
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Submit Botanical Specimen"
        className="glass-surface-strong rounded-3xl shadow-elevated max-w-lg w-full overflow-hidden my-auto"
      >
        <div className="px-6 py-4 bg-gradient-to-r from-[#174C35] to-[#27834A] text-white flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-white/15 flex items-center justify-center">
              <Sprout className="w-4 h-4 text-[#A8CDB4]" />
            </div>
            <div>
              <h3 className="font-bold text-base">Submit Botanical Specimen</h3>
              <p className="text-[11px] text-[#A8CDB4]">Contribute verified field specimens for curator review</p>
            </div>
          </div>
          <button
            onClick={onClose}
            aria-label="Close submission dialog"
            className="text-white/80 hover:text-white p-1.5 rounded-xl hover:bg-white/15 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="p-3 bg-rose-50/90 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200 text-xs rounded-xl flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {success && (
            <div className="p-3 bg-[#EDF5EF] dark:bg-emerald-950/60 border border-[#A8CDB4] dark:border-emerald-700 text-[#174C35] dark:text-emerald-200 text-xs rounded-xl flex items-center gap-2 font-semibold">
              <CheckCircle2 className="w-4 h-4 shrink-0 text-[#27834A]" />
              <span>Specimen submitted successfully for curator review!</span>
            </div>
          )}

          <Input
            label="Proposed Common Name *"
            value={proposedName}
            onChange={(e) => setProposedName(e.target.value)}
            placeholder="e.g. Mountain Mint variant"
            required
          />

          <Input
            label="Scientific Name (if known)"
            value={scientificName}
            onChange={(e) => setScientificName(e.target.value)}
            placeholder="e.g. Mentha sp."
          />

          <div>
            <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5 tracking-wide">
              Field Notes / Habitat
            </label>
            <textarea
              value={userNotes}
              onChange={(e) => setUserNotes(e.target.value)}
              rows={3}
              placeholder="Observed in shady loamy soil; distinct aromatic foliage..."
              className="w-full text-sm rounded-xl border border-[#A8CDB4]/70 dark:border-botanical-700/70 bg-white/80 dark:bg-botanical-950/70 p-3 text-[#193529] dark:text-white focus:outline-none focus:ring-2 focus:ring-[#329B68]/35 focus:border-[#27834A] transition"
            />
          </div>

          {/* Photo upload */}
          <div>
            <label className="block text-xs font-semibold text-[#193529] dark:text-sage-200 mb-1.5 tracking-wide">
              Specimen Photograph * (Max 5 MB)
            </label>
            {previewUrl ? (
              <div className="relative rounded-2xl overflow-hidden border border-[#A8CDB4]/70 h-44 bg-[#EDF5EF]/60 dark:bg-botanical-950/60 flex items-center justify-center">
                <img
                  src={previewUrl}
                  alt="Specimen preview"
                  className="h-full w-full object-contain"
                />
                <button
                  type="button"
                  onClick={() => {
                    setFile(null);
                    setPreviewUrl('');
                  }}
                  aria-label="Remove selected image"
                  className="absolute top-2.5 right-2.5 bg-[#0D2B1E]/75 hover:bg-[#0D2B1E] text-white p-1.5 rounded-full text-xs backdrop-blur-sm"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <label className="border-2 border-dashed border-[#A8CDB4] dark:border-botanical-700 hover:border-[#27834A] rounded-2xl p-6 flex flex-col items-center justify-center cursor-pointer bg-[#EDF5EF]/45 dark:bg-botanical-900/40 hover:bg-[#EDF5EF]/80 transition">
                <div className="w-11 h-11 rounded-2xl bg-white/90 dark:bg-botanical-950 flex items-center justify-center text-[#27834A] mb-2 shadow-subtle">
                  <Upload className="w-5 h-5" />
                </div>
                <span className="text-sm font-semibold text-[#193529] dark:text-white">
                  Click or choose plant photograph
                </span>
                <span className="text-xs text-[#718477] dark:text-sage-400 mt-0.5">
                  JPG, PNG, or WEBP up to 5 MB
                </span>
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={handleFileChange}
                  className="hidden"
                />
              </label>
            )}
          </div>

          <div className="pt-2 flex justify-end gap-2.5">
            <Button variant="outline" type="button" onClick={onClose} disabled={loading}>
              Cancel
            </Button>
            <Button variant="primary" type="submit" loading={loading} disabled={success}>
              Submit for Review
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
