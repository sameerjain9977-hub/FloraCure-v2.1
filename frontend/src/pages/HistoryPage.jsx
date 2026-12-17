import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Trash2, Calendar, BookOpen, AlertCircle, ScanLine } from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Card from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import EmptyState from '../components/ui/EmptyState';
import LoadingSkeleton from '../components/ui/LoadingSkeleton';
import { ConfirmationDialog } from '../components/ui/Modal';
import BotanicalImage from '../components/ui/BotanicalImage';
import HerbDrawer from '../components/herbs/HerbDrawer';
import { getScanHistory, deleteScanRecord } from '../services/identification';
import { getHerbById } from '../services/herbs';
import { resolveBackendAsset } from '../services/apiBase';

export default function HistoryPage() {
  const navigate = useNavigate();
  const [scans, setScans] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [scanToDelete, setScanToDelete] = useState(null);

  // Herb detail drawer
  const [selectedHerb, setSelectedHerb] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);

  const fetchHistory = () => {
    setLoading(true);
    getScanHistory({ page: 1, pageSize: 50 })
      .then((data) => {
        setScans(data.items);
        setTotal(data.total);
        setLoading(false);
      })
      .catch(() => {
        setError('Failed to load identification history.');
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleConfirmDelete = async () => {
    if (!scanToDelete) return;
    try {
      await deleteScanRecord(scanToDelete.id);
      setScans((prev) => prev.filter((s) => s.id !== scanToDelete.id));
      setTotal((t) => Math.max(t - 1, 0));
    } catch {
      alert('Failed to delete scan record.');
    } finally {
      setScanToDelete(null);
    }
  };

  const handleOpenHerb = async (herbId) => {
    if (!herbId) return;
    try {
      const herbData = await getHerbById(herbId);
      setSelectedHerb(herbData);
      setDrawerOpen(true);
    } catch (err) {
      console.error('Failed to load herb profile:', err);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Identification History"
        description="Review your authenticated plant scans, predicted species, and confidence scores."
        badge={<Badge variant="botanical">{total} Recorded</Badge>}
        actions={
          <Button icon={ScanLine} onClick={() => navigate('/identify')}>
            New Scan
          </Button>
        }
      />

      {loading ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <Card key={i} className="p-4 flex items-center justify-between gap-4">
              <LoadingSkeleton className="h-14 w-14 rounded-xl" />
              <LoadingSkeleton className="h-5 w-1/3" />
              <LoadingSkeleton className="h-6 w-20 rounded-full" />
            </Card>
          ))}
        </div>
      ) : error ? (
        <div className="p-4 glass-surface border-rose-200 text-rose-700 text-sm rounded-2xl flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      ) : scans.length === 0 ? (
        <EmptyState
          icon={ScanLine}
          title="No scan history found"
          description="Your plant identifications will appear here after you scan specimens in the Identification Studio."
          actionText="Scan a Plant Now"
          onAction={() => navigate('/identify')}
        />
      ) : (
        <div className="space-y-3">
          {scans.map((scan) => (
            <Card
              key={scan.id}
              hover
              className="p-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
            >
              <div className="flex items-center gap-4 min-w-0">
                <div className="w-16 h-16 rounded-2xl overflow-hidden bg-[#EDF5EF] border border-[#A8CDB4]/55 shrink-0">
                  <BotanicalImage
                    src={resolveBackendAsset(scan.thumbnail_path || scan.image_path)}
                    commonName={scan.predicted_label}
                    alt={scan.predicted_label}
                    className="w-full h-full"
                  />
                </div>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-serif font-bold text-base text-[#193529] dark:text-white">
                      {scan.predicted_label}
                    </h3>
                    <Badge variant="sage" size="sm">
                      {(scan.confidence * 100).toFixed(1)}% match
                    </Badge>
                  </div>
                  {scan.scientific_name && (
                    <p className="text-xs italic font-serif text-[#27834A] dark:text-[#A8CDB4] mt-0.5">
                      {scan.scientific_name}
                    </p>
                  )}
                  <p className="text-[11px] text-[#718477] dark:text-sage-400 flex items-center gap-1.5 mt-1">
                    <Calendar className="w-3 h-3" />
                    {new Date(scan.created_at).toLocaleString()}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2 self-end sm:self-center">
                {scan.matched_herb_id && (
                  <Button
                    variant="outline"
                    size="sm"
                    icon={BookOpen}
                    onClick={() => handleOpenHerb(scan.matched_herb_id)}
                  >
                    Botanical Profile
                  </Button>
                )}
                <button
                  onClick={() => setScanToDelete(scan)}
                  className="p-2 text-[#718477] hover:text-rose-600 hover:bg-rose-50/80 dark:hover:bg-rose-950/50 rounded-xl transition"
                  title="Delete scan"
                  aria-label="Delete scan record"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <ConfirmationDialog
        isOpen={Boolean(scanToDelete)}
        onClose={() => setScanToDelete(null)}
        onConfirm={handleConfirmDelete}
        title="Remove Scan Record?"
        message={`Remove the "${scanToDelete?.predicted_label}" identification entry from your personal history?`}
        confirmText="Delete Scan"
        danger
      />

      <HerbDrawer
        herb={selectedHerb}
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />
    </div>
  );
}
