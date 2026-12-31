import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Upload,
  Camera,
  Sparkles,
  AlertCircle,
  CheckCircle2,
  Loader2,
  BookOpen,
  AlertTriangle,
  ScanLine,
  RotateCcw,
  Leaf,
  ShieldAlert,
  ArrowRight,
} from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import BotanicalImage from '../components/ui/BotanicalImage';
import HerbDrawer from '../components/herbs/HerbDrawer';
import { identifyPlantImage } from '../services/identification';
import { getHerbById } from '../services/herbs';

export default function IdentifyPage() {
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [scanning, setScanning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [previewError, setPreviewError] = useState(false);

  useEffect(() => {
    if (!file) {
      setPreviewUrl('');
      setPreviewError(false);
      return undefined;
    }

    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);
    setPreviewError(false);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file]);

  // Herb detail drawer state
  const [drawerHerb, setDrawerHerb] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [loadingHerb, setLoadingHerb] = useState(false);

  const handleFileDrop = (e) => {
    e.preventDefault();
    const droppedFile = e.dataTransfer?.files?.[0];
    if (droppedFile) handleSelectFile(droppedFile);
  };

  const handleFileInput = (e) => {
    const input = e.currentTarget;
    const selected = input.files?.[0];
    // Permit selecting or capturing the same image again after removing it.
    input.value = '';
    if (selected) handleSelectFile(selected);
  };

  const handleSelectFile = (selected) => {
    const supportedTypes = ['image/jpeg', 'image/png', 'image/webp'];
    const hasSupportedExtension = /\.(jpe?g|png|webp)$/i.test(selected.name || '');
    if (selected.type ? !supportedTypes.includes(selected.type.toLowerCase()) : !hasSupportedExtension) {
      setError('This image format is not supported. Choose a JPG, PNG, or WEBP photo.');
      return;
    }
    if (selected.size > 5 * 1024 * 1024) {
      setError('File size exceeds the 5 MB limit. Please select a smaller image.');
      return;
    }
    setFile(selected);
    setResult(null);
    setError('');
    setPreviewError(false);
  };

  const handleIdentify = async () => {
    if (!file) return;
    setScanning(true);
    setError('');

    try {
      const data = await identifyPlantImage(file);
      setResult(data);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(detail || (err.request
        ? 'Cannot reach FloraCure on the network. Check that both devices are on the same Wi-Fi and the Mac backend is running.'
        : 'Plant identification failed. Please ensure the image is clear and try again.'));
    } finally {
      setScanning(false);
    }
  };

  const handleViewHerbProfile = async (herbId) => {
    if (!herbId) return;
    setLoadingHerb(true);
    try {
      const herbData = await getHerbById(herbId);
      setDrawerHerb(herbData);
      setDrawerOpen(true);
    } catch (err) {
      console.error('Failed to load herb profile:', err);
    } finally {
      setLoadingHerb(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Plant Identification & Health Studio"
        description="Upload or capture a clear leaf photograph to receive simultaneous species recognition and plant disease screening from one photo."
        badge={<Badge variant="botanical">Dual Botanical AI</Badge>}
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Image Upload, Camera Access & Preview */}
        <Card variant="elevated" className="lg:col-span-5 p-5 sm:p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base text-[#174C35] dark:text-white flex items-center gap-2">
              <ScanLine className="w-4 h-4 text-[#27834A]" />
              <span>Specimen Input</span>
            </h3>
            <span className="text-[11px] font-semibold text-[#718477] dark:text-sage-300">
              JPG / PNG / WEBP • Max 5 MB
            </span>
          </div>

          {error && (
            <div className="p-3.5 bg-rose-50/90 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800 text-rose-800 dark:text-rose-200 text-xs sm:text-sm rounded-xl flex items-center gap-2.5">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {previewUrl ? (
            <div className="space-y-4">
              {/* Scanner Viewfinder Frame (Ref 3 inspired) */}
              <div className="relative h-72 rounded-2xl overflow-hidden bg-[#0D2B1E]/10 dark:bg-botanical-950 border border-[#A8CDB4]/60 dark:border-botanical-700 flex items-center justify-center p-2">
                {previewError ? (
                  <div className="px-5 text-center text-sm text-[#718477] dark:text-sage-300" role="status">
                    Preview unavailable for this image on this browser. The selected file is retained for analysis.
                  </div>
                ) : (
                  <img
                    src={previewUrl}
                    alt="Selected plant specimen preview"
                    className="w-full h-full object-contain rounded-xl"
                    onError={() => setPreviewError(true)}
                  />
                )}

                {/* Viewfinder corner brackets */}
                <span className="pointer-events-none absolute top-3 left-3 w-5 h-5 border-t-2 border-l-2 border-[#329B68] rounded-tl-md" />
                <span className="pointer-events-none absolute top-3 right-3 w-5 h-5 border-t-2 border-r-2 border-[#329B68] rounded-tr-md" />
                <span className="pointer-events-none absolute bottom-3 left-3 w-5 h-5 border-b-2 border-l-2 border-[#329B68] rounded-bl-md" />
                <span className="pointer-events-none absolute bottom-3 right-3 w-5 h-5 border-b-2 border-r-2 border-[#329B68] rounded-br-md" />

                {scanning && (
                  <div className="absolute inset-0 bg-[#0D2B1E]/70 backdrop-blur-sm flex flex-col items-center justify-center text-white space-y-3">
                    <div className="absolute inset-x-4 top-1/2 h-0.5 bg-gradient-to-r from-transparent via-[#A8CDB4] to-transparent animate-pulse" />
                    <Loader2 className="w-9 h-9 animate-spin text-[#A8CDB4]" />
                    <span className="text-xs font-bold tracking-widest uppercase">
                      Analyzing Botanical Features...
                    </span>
                  </div>
                )}
              </div>

              <div className="flex gap-2.5">
                <Button
                  variant="outline"
                  icon={RotateCcw}
                  className="w-1/3"
                  onClick={() => {
                    setFile(null);
                    setResult(null);
                    setPreviewError(false);
                  }}
                  disabled={scanning}
                >
                  Change
                </Button>
                <Button
                  variant="primary"
                  icon={Sparkles}
                  className="w-2/3"
                  onClick={handleIdentify}
                  loading={scanning}
                >
                  {scanning ? 'Analyzing...' : 'Identify Plant'}
                </Button>
              </div>
            </div>
          ) : (
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleFileDrop}
              className="border-2 border-dashed border-[#A8CDB4] dark:border-botanical-700 hover:border-[#27834A] rounded-2xl p-7 sm:p-8 flex flex-col items-center justify-center text-center bg-[#EDF5EF]/55 dark:bg-botanical-900/40 hover:bg-[#EDF5EF]/90 transition-all"
            >
              <div className="w-14 h-14 rounded-2xl bg-white/90 dark:bg-botanical-950 border border-[#A8CDB4]/60 flex items-center justify-center text-[#27834A] mb-3.5 shadow-subtle">
                <Upload className="w-6 h-6" />
              </div>
              <h4 className="font-bold text-[#193529] dark:text-white text-sm mb-1">
                Drag and drop a leaf or plant photo
              </h4>
              <p className="text-xs text-[#718477] dark:text-sage-300 mb-5">
                Or select from device gallery or camera
              </p>

              <div className="flex flex-wrap items-center justify-center gap-2.5">
                <label className="inline-flex items-center gap-1.5 px-4 py-2.5 bg-gradient-to-br from-[#174C35] to-[#27834A] hover:from-[#1B5A37] hover:to-[#329B68] text-white rounded-xl text-xs font-semibold cursor-pointer shadow-botanical transition">
                  <Upload className="w-3.5 h-3.5" />
                  <span>Browse Files</span>
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={handleFileInput}
                    className="hidden"
                  />
                </label>

                <label className="inline-flex items-center gap-1.5 px-4 py-2.5 glass-surface hover:bg-white text-[#174C35] dark:text-white rounded-xl text-xs font-semibold cursor-pointer transition">
                  <Camera className="w-3.5 h-3.5 text-[#27834A]" />
                  <span>Use Camera</span>
                  <input
                    type="file"
                    accept="image/*"
                    capture="environment"
                    onChange={handleFileInput}
                    className="hidden"
                  />
                </label>
              </div>
            </div>
          )}

          <div className="text-xs text-[#718477] dark:text-sage-300 leading-relaxed pt-3 border-t border-[#174C35]/10 dark:border-botanical-800/60">
            <strong className="text-[#193529] dark:text-white">Photography Tips:</strong> Place a single leaf against an even, well-lit surface to maximize venation visibility and classification accuracy.
          </div>
        </Card>

        {/* Right Column: Dual Identification & Disease Screening Results */}
        <div className="lg:col-span-7 space-y-4">
          {result ? (() => {
            const herbPred = result.herb_prediction || {
              available: true,
              status: result.confidence >= 0.5 ? 'confident' : 'uncertain',
              confidence_threshold: 0.5,
              predicted_label: result.predicted_label,
              scientific_name: result.scientific_name,
              confidence: result.confidence,
              matched_herb_id: result.matched_herb_id,
              top_predictions: result.top_predictions || [],
            };
            const diseasePred = result.disease_prediction || null;
            const herbTopList = herbPred.top_predictions || [];
            const diseaseTopList = diseasePred?.top_predictions || [];
            const herbUncertain = herbPred.available && herbPred.status === 'uncertain';
            const diseaseUncertain = diseasePred?.available && diseasePred.status === 'uncertain';

            return (
              <Card variant="elevated" className="p-6 space-y-6">
                <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#174C35]/10 dark:border-botanical-800/60">
                  <div className="flex items-center gap-3">
                    <span className="p-2.5 bg-[#EDF5EF] dark:bg-botanical-900 text-[#27834A] dark:text-emerald-300 rounded-xl border border-[#A8CDB4]/50">
                      <CheckCircle2 className="w-5 h-5" />
                    </span>
                    <div>
                      <h3 className="font-serif font-bold text-lg text-[#174C35] dark:text-white">
                        Dual Botanical Analysis Complete
                      </h3>
                      <p className="text-xs text-[#718477] dark:text-sage-300">
                        Species identification and leaf health screening analyzed from your photograph
                      </p>
                    </div>
                  </div>
                  <Badge variant="primary">Herb + Leaf Health</Badge>
                </div>

                {/* 1. Independent Herb Identification Result */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider flex items-center gap-1.5">
                      <Leaf className="w-3.5 h-3.5 text-[#27834A]" />
                      <span>Plant Species Identification</span>
                    </h4>
                    {herbPred.available ? (
                      <Badge variant={herbUncertain ? 'warning' : 'success'}>
                        {herbUncertain ? 'Uncertain Match' : 'Confident Match'}
                      </Badge>
                    ) : (
                      <Badge variant="warning">Unavailable</Badge>
                    )}
                  </div>

                  {herbPred.available ? (
                    <div className="space-y-4">
                      {herbUncertain && herbPred.message && (
                        <div className="p-3.5 bg-amber-50/90 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 rounded-xl flex items-start gap-2.5 text-xs text-amber-900 dark:text-amber-100">
                          <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                          <span>{herbPred.message}</span>
                        </div>
                      )}

                      <div className={`${herbUncertain ? 'bg-amber-50/50 dark:bg-amber-950/20 border border-amber-200/70' : 'glass-tint-emerald'} rounded-2xl p-5 space-y-4`}>
                        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                          <div className="flex items-center gap-4 min-w-0">
                            <div className="w-16 h-16 rounded-xl overflow-hidden border border-[#A8CDB4]/70 flex-shrink-0 shadow-sm">
                              <BotanicalImage
                                commonName={herbPred.predicted_label}
                                scientificName={herbPred.scientific_name}
                                className="w-full h-full"
                              />
                            </div>
                            <div className="min-w-0">
                              <span className="text-[11px] uppercase tracking-wider font-bold text-[#27834A] dark:text-[#A8CDB4]">
                                {herbUncertain ? 'Low-Confidence Candidate' : 'Primary Candidate'}
                              </span>
                              <h2 className="text-2xl font-serif font-bold text-[#174C35] dark:text-white mt-0.5 truncate">
                                {herbPred.predicted_label}
                              </h2>
                              {herbPred.scientific_name && (
                                <p className="text-sm italic font-serif text-[#27834A] dark:text-emerald-300 truncate">
                                  {herbPred.scientific_name}
                                </p>
                              )}
                            </div>
                          </div>

                          <div className="sm:text-right flex-shrink-0">
                            <span className="text-3xl font-extrabold font-mono text-[#174C35] dark:text-white">
                              {((herbPred.confidence || 0) * 100).toFixed(1)}%
                            </span>
                            <p className="text-[11px] text-[#27834A] dark:text-[#A8CDB4] font-semibold">
                              Species Confidence
                            </p>
                          </div>
                        </div>

                        <div className="w-full bg-[#A8CDB4]/40 dark:bg-botanical-900 rounded-full h-2.5 overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all duration-700 ease-out ${
                              herbUncertain
                                ? 'bg-amber-500'
                                : 'bg-gradient-to-r from-[#27834A] to-[#329B68]'
                            }`}
                            style={{ width: `${(herbPred.confidence || 0) * 100}%` }}
                          />
                        </div>

                        {herbPred.matched_herb_id && (
                          <Button
                            variant="primary"
                            size="sm"
                            icon={BookOpen}
                            loading={loadingHerb}
                            onClick={() => handleViewHerbProfile(herbPred.matched_herb_id)}
                          >
                            View Full Botanical Profile
                          </Button>
                        )}
                      </div>

                      {herbTopList.length > 1 && (
                        <div className="space-y-2">
                          <p className="text-[11px] font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider">
                            Alternative Species Candidates
                          </p>
                          {herbTopList.slice(1).map((pred, i) => (
                            <div
                              key={i}
                              className="flex items-center justify-between p-3 rounded-xl glass-surface"
                            >
                              <div className="min-w-0">
                                <span className="font-bold text-sm text-[#193529] dark:text-white">
                                  {pred.herb_name}
                                </span>
                                {pred.scientific_name && (
                                  <span className="text-xs italic text-[#718477] dark:text-sage-300 ml-2">
                                    {pred.scientific_name}
                                  </span>
                                )}
                              </div>
                              <div className="flex items-center gap-3 flex-shrink-0">
                                <div className="w-20 bg-[#EDF5EF] dark:bg-botanical-900 rounded-full h-1.5 overflow-hidden hidden sm:block">
                                  <div
                                    className="bg-[#329B68] h-full rounded-full"
                                    style={{ width: `${pred.confidence * 100}%` }}
                                  />
                                </div>
                                <span className="text-xs font-mono font-bold text-[#174C35] dark:text-[#A8CDB4] w-12 text-right">
                                  {(pred.confidence * 100).toFixed(1)}%
                                </span>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="p-4 rounded-2xl bg-amber-50/80 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 flex items-start gap-3 text-xs text-amber-900 dark:text-amber-100">
                      <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                      <div>
                        <strong className="block mb-0.5">Species Recognition Temporarily Unavailable</strong>
                        <span>{herbPred.message || 'Leaf health screening remains available below.'}</span>
                      </div>
                    </div>
                  )}
                </div>

                {/* 2. Independent Plant Disease Classification Result */}
                {diseasePred && (
                  <div className="space-y-3 pt-4 border-t border-[#174C35]/10 dark:border-botanical-800/60">
                    <div className="flex items-center justify-between">
                      <h4 className="text-xs font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider flex items-center gap-1.5">
                        <ShieldAlert className="w-3.5 h-3.5 text-[#27834A]" />
                        <span>Plant Disease & Leaf Health Screening</span>
                      </h4>
                      {diseasePred.available ? (
                        <Badge
                          variant={
                            diseaseUncertain
                              ? 'warning'
                              : diseasePred.is_healthy
                                ? 'success'
                                : 'danger'
                          }
                        >
                          {diseaseUncertain
                            ? 'Uncertain Result'
                            : diseasePred.is_healthy
                              ? 'Healthy Foliage'
                              : 'Symptom Detected'}
                        </Badge>
                      ) : (
                        <Badge variant="warning">Unavailable</Badge>
                      )}
                    </div>

                    {diseasePred.available ? (
                      <div className="space-y-3">
                        {diseaseUncertain && diseasePred.message && (
                          <div className="p-3.5 bg-amber-50/90 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 rounded-xl flex items-start gap-2.5 text-xs text-amber-900 dark:text-amber-100">
                            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                            <span>{diseasePred.message}</span>
                          </div>
                        )}

                        <div
                          className={`rounded-2xl p-5 space-y-3 border ${
                            diseaseUncertain
                              ? 'bg-amber-50/50 dark:bg-amber-950/20 border-amber-200/70 dark:border-amber-800/40'
                              : diseasePred.is_healthy
                                ? 'glass-tint-emerald border-[#A8CDB4]/50'
                                : 'bg-rose-50/60 dark:bg-rose-950/25 border-rose-200/80 dark:border-rose-800/50'
                          }`}
                        >
                          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                            <div className="min-w-0">
                              <span className="text-[11px] uppercase tracking-wider font-bold text-[#718477] dark:text-sage-300">
                                {diseaseUncertain
                                  ? 'Closest Visual Pattern (Low Confidence)'
                                  : diseasePred.is_healthy
                                    ? 'Leaf Health Status'
                                    : `Detected Condition • Severity: ${diseasePred.severity_level || 'moderate'}`}
                              </span>
                              <h3 className="text-xl font-serif font-bold text-[#174C35] dark:text-white mt-0.5">
                                {diseasePred.display_name}
                              </h3>
                              {diseasePred.summary && (
                                <p className="text-xs text-[#193529]/80 dark:text-sage-200 mt-1.5 leading-relaxed">
                                  {diseasePred.summary}
                                </p>
                              )}
                            </div>

                            <div className="sm:text-right flex-shrink-0">
                              <span className="text-2xl font-extrabold font-mono text-[#174C35] dark:text-white">
                                {((diseasePred.confidence || 0) * 100).toFixed(1)}%
                              </span>
                              <p className="text-[11px] text-[#718477] dark:text-sage-300 font-semibold">
                                Health Confidence
                              </p>
                            </div>
                          </div>

                          <div className="w-full bg-white/60 dark:bg-botanical-900 rounded-full h-2 overflow-hidden">
                            <div
                              className={`h-full rounded-full transition-all duration-700 ease-out ${
                                diseaseUncertain
                                  ? 'bg-amber-500'
                                  : diseasePred.is_healthy
                                    ? 'bg-emerald-600'
                                    : 'bg-rose-500'
                              }`}
                              style={{ width: `${(diseasePred.confidence || 0) * 100}%` }}
                            />
                          </div>

                          {!diseasePred.is_healthy && (
                            <div className="pt-1">
                              <Link
                                to="/disease-guidance"
                                className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#174C35] dark:text-[#A8CDB4] hover:underline"
                              >
                                <span>Open Plant Disease Management & Care Guide</span>
                                <ArrowRight className="w-3.5 h-3.5" />
                              </Link>
                            </div>
                          )}
                        </div>

                        {diseaseTopList.length > 1 && (
                          <div className="space-y-2">
                            <p className="text-[11px] font-bold text-[#718477] dark:text-sage-400 uppercase tracking-wider">
                              Differential Pathology Breakdown
                            </p>
                            {diseaseTopList.slice(1).map((item, i) => (
                              <div
                                key={i}
                                className="flex items-center justify-between p-3 rounded-xl glass-surface"
                              >
                                <span className="font-semibold text-xs sm:text-sm text-[#193529] dark:text-white truncate">
                                  {item.display_name}
                                </span>
                                <span className="text-xs font-mono font-bold text-[#174C35] dark:text-[#A8CDB4] ml-3 flex-shrink-0">
                                  {(item.confidence * 100).toFixed(1)}%
                                </span>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="p-4 rounded-2xl bg-amber-50/80 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 flex items-start gap-3 text-xs text-amber-900 dark:text-amber-100">
                        <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                        <div>
                          <strong className="block mb-0.5">Disease Classifier Temporarily Unavailable</strong>
                          <span>{diseasePred.message || 'Species identification result above remains valid.'}</span>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {/* Botanical Advisory */}
                <div className="bg-amber-50/85 dark:bg-amber-950/40 border border-amber-200/80 dark:border-amber-800/50 rounded-2xl p-4 flex items-start gap-3 text-xs text-amber-950 dark:text-amber-100 leading-relaxed">
                  <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                  <div>
                    <strong>Botanical Verification Advisory:</strong> Automated species and plant disease screening results support horticultural care decisions and educational review. Inspect stem, underside foliage, and root moisture before applying plant treatments.
                  </div>
                </div>
              </Card>
            );
          })() : (
            <Card className="p-8 sm:p-10 text-center space-y-5 flex flex-col items-center justify-center min-h-[400px]">
              <div className="grid grid-cols-3 gap-2.5 w-full max-w-xs">
                <div className="h-20 rounded-xl overflow-hidden border border-white/70 shadow-sm">
                  <BotanicalImage commonName="Tulsi" className="w-full h-full" />
                </div>
                <div className="h-20 rounded-xl overflow-hidden border border-white/70 shadow-sm -mt-2">
                  <BotanicalImage commonName="Neem" className="w-full h-full" />
                </div>
                <div className="h-20 rounded-xl overflow-hidden border border-white/70 shadow-sm">
                  <BotanicalImage commonName="Aloe Vera" className="w-full h-full" />
                </div>
              </div>
              <div className="max-w-md space-y-2">
                <h3 className="font-serif font-bold text-xl text-[#174C35] dark:text-white">
                  Ready for Dual Botanical Recognition
                </h3>
                <p className="text-xs sm:text-sm text-[#718477] dark:text-sage-300 leading-relaxed">
                  Upload a single clear leaf photograph to receive both plant species recognition and plant disease & health screening simultaneously, complete with confidence indicators.
                </p>
              </div>
            </Card>
          )}
        </div>
      </div>

      <HerbDrawer
        herb={drawerHerb}
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />
    </div>
  );
}
