import React from 'react';
import { X, ExternalLink, Sparkles, BookOpen, AlertTriangle, Layers, Camera } from 'lucide-react';
import Badge from '../ui/Badge';
import Button from '../ui/Button';
import BotanicalImage, { resolveHerbDisplayPhoto } from '../ui/BotanicalImage';

export default function HerbDrawer({ herb, isOpen, onClose }) {
  if (!isOpen || !herb) return null;

  const photoMeta = resolveHerbDisplayPhoto(herb);

  return (
    <div className="fixed inset-0 z-50 overflow-hidden">
      <div
        className="absolute inset-0 bg-[#0D2B1E]/45 backdrop-blur-sm transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      <div className="fixed inset-y-0 right-0 max-w-full flex pl-6 sm:pl-10">
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`${herb.common_name} monograph`}
          className="w-screen max-w-xl glass-surface-strong shadow-2xl flex flex-col border-l border-white/65 dark:border-botanical-800"
        >
          {/* Photographic Botanical Header */}
          <div className="relative h-60 sm:h-64 flex-shrink-0 overflow-hidden bg-[#174C35]">
            <BotanicalImage
              src={photoMeta?.url}
              commonName={herb.common_name}
              scientificName={herb.scientific_name}
              alt={`${herb.common_name} (${herb.scientific_name || 'medicinal herb'}) botanical photograph`}
              lazy={false}
              className="w-full h-full"
              imgClassName="w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#0D2B1E] via-[#174C35]/60 to-[#0D2B1E]/25" />

            <button
              onClick={onClose}
              aria-label="Close herb monograph"
              className="absolute top-4 right-4 p-2 rounded-xl bg-black/30 hover:bg-black/50 text-white backdrop-blur-md border border-white/20 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>

            <div className="absolute inset-x-0 bottom-0 p-5 sm:p-6 text-white">
              <div className="flex flex-wrap items-center gap-2 mb-2">
                <Badge variant={herb.is_model_supported ? 'primary' : 'secondary'} size="sm">
                  {herb.is_model_supported ? 'AI Identifiable (40-Class)' : 'Botanical Reference'}
                </Badge>
                {herb.family && (
                  <span className="text-xs px-2.5 py-0.5 rounded-full bg-white/15 backdrop-blur-md text-[#EDF5EF] border border-white/25 font-medium">
                    {herb.family}
                  </span>
                )}
              </div>

              <h2 className="text-2xl sm:text-3xl font-serif font-bold text-white tracking-tight leading-tight">
                {herb.common_name}
              </h2>
              {herb.scientific_name && (
                <p className="text-[#A8CDB4] italic text-sm sm:text-base font-serif mt-0.5">
                  {herb.scientific_name}
                </p>
              )}
              {herb.synonyms && (
                <p className="text-white/75 text-xs mt-1 truncate">
                  Syn: {herb.synonyms}
                </p>
              )}
            </div>
          </div>

          {/* Scrollable Monograph Content */}
          <div className="flex-1 overflow-y-auto botanical-scroll p-5 sm:p-6 space-y-5 text-[#193529] dark:text-botanical-100">
            {photoMeta?.attribution && (
              <div className="flex items-center gap-2 text-[11px] text-[#718477] dark:text-sage-300 bg-[#EDF5EF]/75 dark:bg-botanical-900/60 px-3 py-2 rounded-xl border border-[#A8CDB4]/40 dark:border-botanical-700/50">
                <Camera className="w-3.5 h-3.5 text-[#27834A] flex-shrink-0" />
                <span className="truncate">
                  {photoMeta.attribution}
                  {photoMeta.license ? ` • License: ${photoMeta.license}` : ''}
                </span>
              </div>
            )}

            {/* Description */}
            {herb.description && (
              <div>
                <h3 className="text-xs font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <BookOpen className="w-4 h-4 text-[#27834A]" /> Botanical Overview
                </h3>
                <p className="text-sm leading-relaxed glass-surface p-4 rounded-2xl">
                  {herb.description}
                </p>
              </div>
            )}

            {/* Traditional Uses */}
            {herb.traditional_uses && (
              <div>
                <h3 className="text-xs font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <Sparkles className="w-4 h-4 text-[#27834A]" /> Traditional & Ethnobotanical Context
                </h3>
                <p className="text-sm leading-relaxed glass-tint-emerald p-4 rounded-2xl">
                  {herb.traditional_uses}
                </p>
              </div>
            )}

            {/* Preparation Methods */}
            {herb.preparation_methods && (
              <div>
                <h3 className="text-xs font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <Layers className="w-4 h-4 text-[#27834A]" /> Documented Preparation Notes
                </h3>
                <p className="text-sm leading-relaxed glass-surface p-4 rounded-2xl">
                  {herb.preparation_methods}
                </p>
              </div>
            )}

            {/* Safety & Contraindications */}
            {(herb.safety_precautions || herb.contraindications) && (
              <div className="bg-amber-50/85 dark:bg-amber-950/40 backdrop-blur-md border border-amber-200/80 dark:border-amber-800/50 p-4 rounded-2xl space-y-2.5">
                <div className="flex items-center gap-2 text-amber-900 dark:text-amber-200 font-bold text-sm">
                  <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
                  <span>Safety, Toxicity & Precautions</span>
                </div>
                {herb.safety_precautions && (
                  <p className="text-xs text-amber-950/90 dark:text-amber-100/90 leading-relaxed">
                    <strong>Precautions:</strong> {herb.safety_precautions}
                  </p>
                )}
                {herb.contraindications && (
                  <p className="text-xs text-amber-950/90 dark:text-amber-100/90 leading-relaxed">
                    <strong>Contraindications:</strong> {herb.contraindications}
                  </p>
                )}
              </div>
            )}

            {/* Taxonomy & External Databases */}
            <div className="border-t border-[#174C35]/10 dark:border-botanical-800 pt-4 space-y-3">
              <h3 className="text-xs font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider">
                Taxonomic Registry & Data Provenance
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
                {herb.gbif_taxon_key && (
                  <a
                    href={`https://www.gbif.org/species/${herb.gbif_taxon_key}`}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center justify-between p-3 rounded-xl glass-surface hover:border-[#329B68] transition-colors"
                  >
                    <span className="font-semibold">GBIF Taxon Key</span>
                    <span className="text-[#27834A] dark:text-emerald-300 font-mono font-bold flex items-center gap-1">
                      {herb.gbif_taxon_key} <ExternalLink className="w-3 h-3" />
                    </span>
                  </a>
                )}
                {herb.inaturalist_taxon_id && (
                  <a
                    href={`https://www.inaturalist.org/taxa/${herb.inaturalist_taxon_id}`}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center justify-between p-3 rounded-xl glass-surface hover:border-[#329B68] transition-colors"
                  >
                    <span className="font-semibold">iNaturalist ID</span>
                    <span className="text-[#27834A] dark:text-emerald-300 font-mono font-bold flex items-center gap-1">
                      {herb.inaturalist_taxon_id} <ExternalLink className="w-3 h-3" />
                    </span>
                  </a>
                )}
              </div>

              {herb.dataset_sources && (
                <p className="text-xs text-[#718477] dark:text-sage-300">
                  <span className="font-semibold text-[#193529] dark:text-white">Dataset Sources:</span>{' '}
                  {herb.dataset_sources}
                </p>
              )}

              {herb.attribution && (
                <p className="text-xs text-[#718477] dark:text-sage-400 italic">
                  Attribution: {herb.attribution}
                </p>
              )}
            </div>
          </div>

          {/* Footer */}
          <div className="p-4 border-t border-[#174C35]/10 dark:border-botanical-800/70 bg-[#EDF5EF]/60 dark:bg-botanical-950/60 flex justify-end">
            <Button variant="outline" onClick={onClose}>
              Close Monograph
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
