import React, { useState } from 'react';
import { Sprout } from 'lucide-react';
import { getHerbPhoto } from '../../data/herbPhotos';

export function BotanicalImage({
  src,
  commonName,
  scientificName,
  alt,
  className = '',
  imgClassName = 'w-full h-full object-cover',
  lazy = true,
  fallbackLabel,
}) {
  const [hasError, setHasError] = useState(false);
  const catalogPhoto = getHerbPhoto(commonName);
  const resolvedSrc = !hasError ? src || catalogPhoto?.url : null;

  if (!resolvedSrc) {
    return (
      <div
        className={`flex flex-col items-center justify-center bg-gradient-to-br from-[#EDF5EF] via-white/80 to-[#A8CDB4]/35 dark:from-botanical-900 dark:to-botanical-950 text-[#27834A] dark:text-botanical-300 select-none ${className}`}
      >
        <Sprout className="w-9 h-9 opacity-75 mb-1.5" />
        {(fallbackLabel || commonName) && (
          <span className="text-[11px] font-semibold tracking-wide text-[#174C35]/80 dark:text-sage-200 px-3 text-center truncate max-w-full">
            {fallbackLabel || commonName}
          </span>
        )}
        {scientificName && (
          <span className="text-[10px] italic text-[#718477] dark:text-sage-400 px-3 text-center truncate max-w-full">
            {scientificName}
          </span>
        )}
      </div>
    );
  }

  return (
    <img
      src={resolvedSrc}
      alt={alt || `${commonName || 'Botanical specimen'} photograph`}
      loading={lazy ? 'lazy' : 'eager'}
      onError={() => setHasError(true)}
      className={`${imgClassName} ${className}`}
    />
  );
}

export function resolveHerbDisplayPhoto(herb) {
  if (!herb) return null;
  if (herb.default_image) return { url: herb.default_image, attribution: herb.attribution || null, license: null };
  if (herb.primary_image_url) return { url: herb.primary_image_url, attribution: herb.attribution || null, license: null };
  if (herb.images && herb.images.length > 0) {
    const primary = herb.images.find((i) => i.is_primary) || herb.images[0];
    return {
      url: primary.image_url || primary.file_path,
      attribution: primary.attribution || herb.attribution || null,
      license: primary.license || null,
    };
  }
  return getHerbPhoto(herb.common_name);
}

export default BotanicalImage;
