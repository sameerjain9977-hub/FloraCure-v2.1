import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Search,
  Filter,
  BookOpen,
  Plus,
  ChevronLeft,
  ChevronRight,
  Sparkles,
  AlertCircle,
  ArrowUpRight,
} from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import Button from '../components/ui/Button';
import Badge from '../components/ui/Badge';
import Card from '../components/ui/Card';
import EmptyState from '../components/ui/EmptyState';
import { CardSkeleton } from '../components/ui/LoadingSkeleton';
import BotanicalImage, { resolveHerbDisplayPhoto } from '../components/ui/BotanicalImage';
import HerbDrawer from '../components/herbs/HerbDrawer';
import HerbSubmissionModal from '../components/herbs/HerbSubmissionModal';
import { getHerbs, getHerbFamilies } from '../services/herbs';

const QUICK_FILTER_SPECIES = ['Tulsi', 'Aloe Vera', 'Neem', 'Ashwagandha', 'Turmeric', 'Brahmi', 'Mint', 'Amla'];

export default function HerbLibraryPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [herbs, setHerbs] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(18);
  const [search, setSearch] = useState('');
  const [family, setFamily] = useState('');
  const [activeTab, setActiveTab] = useState('all'); // 'all', 'model', 'reference'
  const [families, setFamilies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [selectedHerb, setSelectedHerb] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [submissionModalOpen, setSubmissionModalOpen] = useState(false);

  // Open submission modal when linked from Footer (?submit=1)
  useEffect(() => {
    if (searchParams.get('submit') === '1') {
      setSubmissionModalOpen(true);
      searchParams.delete('submit');
      setSearchParams(searchParams, { replace: true });
    }
  }, [searchParams, setSearchParams]);

  useEffect(() => {
    getHerbFamilies()
      .then((data) => setFamilies(data))
      .catch((err) => console.error('Failed to load families:', err));
  }, []);

  useEffect(() => {
    let isCancelled = false;
    setLoading(true);
    setError('');

    let isModelSupported = null;
    if (activeTab === 'model') isModelSupported = true;
    if (activeTab === 'reference') isModelSupported = false;

    getHerbs({
      page,
      pageSize,
      search: search.trim(),
      family,
      isModelSupported,
    })
      .then((data) => {
        if (!isCancelled) {
          setHerbs(data.items);
          setTotal(data.total);
          setLoading(false);
        }
      })
      .catch(() => {
        if (!isCancelled) {
          setError('Failed to load botanical records.');
          setLoading(false);
        }
      });

    return () => {
      isCancelled = true;
    };
  }, [page, pageSize, search, family, activeTab]);

  const totalPages = Math.ceil(total / pageSize);

  const handleOpenDetail = (herb) => {
    setSelectedHerb(herb);
    setDrawerOpen(true);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Botanical Library"
        description="Explore 60 curated medicinal plant species with verified taxonomic records, safety monographs, and AI vision support indicators."
        badge={<Badge variant="botanical">60 Species Catalog</Badge>}
        actions={
          <Button variant="primary" icon={Plus} onClick={() => setSubmissionModalOpen(true)}>
            Submit Specimen
          </Button>
        }
      />

      {/* Circular Story-Style Quick-Pick Species Strip (Ref 3 inspired) */}
      <div className="flex items-center gap-3 overflow-x-auto pb-1 botanical-scroll">
        {QUICK_FILTER_SPECIES.map((sp) => {
          const isSelected = search.toLowerCase() === sp.toLowerCase();
          return (
            <button
              key={sp}
              type="button"
              onClick={() => {
                setSearch(isSelected ? '' : sp);
                setPage(1);
              }}
              className={`flex items-center gap-2 pr-3.5 pl-1.5 py-1.5 rounded-full border transition-all flex-shrink-0 text-xs font-semibold ${
                isSelected
                  ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white border-transparent shadow-botanical'
                  : 'glass-surface text-[#193529] dark:text-sage-200 hover:border-[#329B68]'
              }`}
            >
              <div className="w-7 h-7 rounded-full overflow-hidden border border-white/70 flex-shrink-0 bg-[#EDF5EF]">
                <BotanicalImage commonName={sp} lazy={false} className="w-full h-full" />
              </div>
              <span>{sp}</span>
            </button>
          );
        })}
      </div>

      {/* Green-Glass Filter Tabs & Search Bar */}
      <Card className="p-4 sm:p-5 space-y-4">
        <div className="flex flex-wrap items-center gap-2 border-b border-[#174C35]/10 dark:border-botanical-800/60 pb-3.5">
          <button
            onClick={() => { setActiveTab('all'); setPage(1); }}
            className={`px-4 py-2 rounded-full text-xs font-semibold transition-all ${
              activeTab === 'all'
                ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white shadow-botanical'
                : 'bg-[#EDF5EF]/80 dark:bg-botanical-900/60 text-[#193529] dark:text-sage-200 hover:bg-[#DCECE0]'
            }`}
          >
            All Species (60)
          </button>
          <button
            onClick={() => { setActiveTab('model'); setPage(1); }}
            className={`px-4 py-2 rounded-full text-xs font-semibold flex items-center gap-1.5 transition-all ${
              activeTab === 'model'
                ? 'bg-gradient-to-r from-[#174C35] to-[#27834A] text-white shadow-botanical'
                : 'bg-[#EDF5EF]/80 dark:bg-botanical-900/60 text-[#193529] dark:text-sage-200 hover:bg-[#DCECE0]'
            }`}
          >
            <Sparkles className={`w-3.5 h-3.5 ${activeTab === 'model' ? 'text-[#A8CDB4]' : 'text-[#27834A]'}`} />
            AI Vision Supported (40)
          </button>
          <button
            onClick={() => { setActiveTab('reference'); setPage(1); }}
            className={`px-4 py-2 rounded-full text-xs font-semibold flex items-center gap-1.5 transition-all ${
              activeTab === 'reference'
                ? 'bg-[#174C35] text-white shadow-botanical'
                : 'bg-[#EDF5EF]/80 dark:bg-botanical-900/60 text-[#193529] dark:text-sage-200 hover:bg-[#DCECE0]'
            }`}
          >
            <BookOpen className="w-3.5 h-3.5" />
            Botanical Reference (20)
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="md:col-span-2 relative">
            <Search className="w-4 h-4 text-[#718477] absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search by common name, scientific name, or synonym..."
              className="w-full text-sm rounded-xl pl-10 pr-4 py-2.5 border border-[#A8CDB4]/65 dark:border-botanical-700/70 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white placeholder-[#718477]/70 focus:bg-white dark:focus:bg-botanical-950 focus:outline-none focus:ring-2 focus:ring-[#329B68]/35 focus:border-[#27834A] transition"
            />
          </div>

          <div className="relative">
            <Filter className="w-4 h-4 text-[#718477] absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <select
              value={family}
              onChange={(e) => { setFamily(e.target.value); setPage(1); }}
              aria-label="Filter by botanical family"
              className="w-full text-sm rounded-xl pl-10 pr-4 py-2.5 border border-[#A8CDB4]/65 dark:border-botanical-700/70 bg-white/80 dark:bg-botanical-950/70 text-[#193529] dark:text-white focus:bg-white dark:focus:bg-botanical-950 focus:outline-none focus:ring-2 focus:ring-[#329B68]/35 focus:border-[#27834A] transition"
            >
              <option value="">All Botanical Families</option>
              {families.map((f) => (
                <option key={f.family} value={f.family}>
                  {f.family} ({f.count})
                </option>
              ))}
            </select>
          </div>
        </div>
      </Card>

      {/* Content Grid */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {Array.from({ length: 6 }).map((_, i) => (
            <CardSkeleton key={i} />
          ))}
        </div>
      ) : error ? (
        <div className="p-5 glass-surface border-rose-200 dark:border-rose-800 rounded-2xl text-rose-700 dark:text-rose-300 text-sm flex items-center gap-3">
          <AlertCircle className="w-5 h-5 shrink-0" />
          <span>{error}</span>
        </div>
      ) : herbs.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No botanical records found"
          description="Try adjusting your search terms or botanical family filter."
          actionText="Reset Filters"
          onAction={() => { setSearch(''); setFamily(''); setActiveTab('all'); setPage(1); }}
        />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {herbs.map((herb) => {
            const photo = resolveHerbDisplayPhoto(herb);
            return (
              <Card
                key={herb.id}
                hover
                onClick={() => handleOpenDetail(herb)}
                className="group overflow-hidden cursor-pointer flex flex-col justify-between"
              >
                <div>
                  <div className="relative h-48 bg-[#EDF5EF] dark:bg-botanical-900 overflow-hidden">
                    <BotanicalImage
                      src={photo?.url}
                      commonName={herb.common_name}
                      scientificName={herb.scientific_name}
                      className="w-full h-full"
                      imgClassName="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-[#0D2B1E]/75 via-transparent to-transparent" />

                    <div className="absolute top-3 right-3">
                      <Badge variant={herb.is_model_supported ? 'primary' : 'secondary'} size="sm">
                        {herb.is_model_supported ? 'AI Model' : 'Reference'}
                      </Badge>
                    </div>

                    {herb.family && (
                      <div className="absolute bottom-3 left-3">
                        <span className="text-[11px] font-semibold text-white bg-black/35 backdrop-blur-md px-2.5 py-1 rounded-full border border-white/20">
                          {herb.family}
                        </span>
                      </div>
                    )}
                  </div>

                  <div className="p-5 pb-3">
                    <h3 className="font-serif font-bold text-lg text-[#193529] dark:text-white group-hover:text-[#27834A] dark:group-hover:text-[#A8CDB4] transition-colors">
                      {herb.common_name}
                    </h3>
                    {herb.scientific_name && (
                      <p className="text-xs italic font-serif text-[#27834A] dark:text-[#A8CDB4] font-medium mt-0.5">
                        {herb.scientific_name}
                      </p>
                    )}

                    <p className="text-xs text-[#718477] dark:text-sage-300 line-clamp-3 leading-relaxed mt-3">
                      {herb.description || herb.traditional_uses || 'Botanical record verified in FloraCure taxonomy database.'}
                    </p>
                  </div>
                </div>

                <div className="px-5 py-3.5 border-t border-[#174C35]/10 dark:border-botanical-800/60 flex items-center justify-between text-xs">
                  <span className="text-[11px] text-[#718477] dark:text-sage-400 font-medium truncate max-w-[55%]">
                    {herb.dataset_sources || 'Verified Taxonomy'}
                  </span>
                  <span className="inline-flex items-center gap-1.5 text-[#174C35] dark:text-[#A8CDB4] font-bold">
                    <span>Monograph</span>
                    <span className="w-6 h-6 rounded-full bg-[#EDF5EF] dark:bg-botanical-900 group-hover:bg-[#27834A] group-hover:text-white flex items-center justify-center transition-colors">
                      <ArrowUpRight className="w-3.5 h-3.5" />
                    </span>
                  </span>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {totalPages > 1 && (
        <Card className="px-5 py-3.5 flex flex-col sm:flex-row items-center justify-between gap-3 text-sm">
          <span className="text-xs text-[#718477] dark:text-sage-300 font-medium">
            Showing {(page - 1) * pageSize + 1}–{Math.min(page * pageSize, total)} of {total} species
          </span>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(p - 1, 1))}
              icon={ChevronLeft}
            >
              Previous
            </Button>
            <span className="text-xs font-bold px-2.5 text-[#174C35] dark:text-white">
              Page {page} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(p + 1, totalPages))}
              icon={ChevronRight}
              iconPosition="right"
            >
              Next
            </Button>
          </div>
        </Card>
      )}

      <HerbDrawer
        herb={selectedHerb}
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />

      <HerbSubmissionModal
        isOpen={submissionModalOpen}
        onClose={() => setSubmissionModalOpen(false)}
        onSuccess={() => {
          setPage(1);
        }}
      />
    </div>
  );
}
