import React from 'react';
import { Link } from 'react-router-dom';
import { Sprout, Leaf, ArrowUpRight, ShieldCheck } from 'lucide-react';

const FOOTER_COLUMNS = [
  {
    title: 'Explore',
    links: [
      { label: 'Dashboard', to: '/' },
      { label: 'Plant Identification', to: '/identify' },
      { label: 'Botanical Library', to: '/herbs' },
      { label: 'Disease Guidance', to: '/disease-guidance' },
    ],
  },
  {
    title: 'Plant Care',
    links: [
      { label: 'AI Botanical Assistant', to: '/assistant' },
      { label: 'Personal Herb Garden', to: '/garden' },
      { label: 'Scan History', to: '/history' },
      { label: 'Plant Care Guidance', to: '/plant-care' },
    ],
  },
  {
    title: 'Support',
    links: [
      { label: 'Contact Us', to: '/contact' },
      { label: 'Help & Support', to: '/help' },
      { label: 'FAQs', to: '/faqs' },
      { label: 'Submit a Specimen', to: '/herbs?submit=1' },
    ],
  },
  {
    title: 'Legal',
    links: [
      { label: 'Privacy Policy', to: '/privacy' },
      { label: 'Terms of Service', to: '/terms' },
      { label: 'Disclaimer', to: '/disclaimer' },
    ],
  },
];

export function Footer() {
  return (
    <footer
      aria-label="FloraCure site footer"
      className="mt-12 relative overflow-hidden bg-gradient-to-br from-[#0D2B1E] via-[#133C29] to-[#174C35] text-[#EDF5EF] border-t border-white/15 pb-24 md:pb-0"
    >
      {/* Subtle botanical glass atmosphere */}
      <div className="absolute -top-28 -right-24 w-80 h-80 rounded-full bg-[#329B68]/15 blur-3xl pointer-events-none" />
      <div className="absolute -bottom-24 left-12 w-72 h-72 rounded-full bg-[#A8CDB4]/10 blur-3xl pointer-events-none" />
      <div className="absolute right-6 bottom-6 opacity-[0.04] pointer-events-none">
        <Leaf className="w-56 h-56 text-white" />
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-14">
        {/* 5-Column Responsive Grid: 1 col mobile, 2 cols tablet, 5 cols desktop */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-8 lg:gap-6">
          {/* Column 1 — FloraCure Brand Identity */}
          <div className="sm:col-span-2 lg:col-span-4 space-y-4 pr-0 lg:pr-6">
            <Link to="/" className="inline-flex items-center space-x-3 group">
              <div className="w-10 h-10 rounded-xl bg-white/12 backdrop-blur-md border border-white/20 flex items-center justify-center shadow-sm group-hover:bg-[#329B68]/30 transition-colors">
                <Sprout className="w-5 h-5 text-[#A8CDB4]" />
              </div>
              <div>
                <span className="text-lg font-extrabold tracking-tight text-white block leading-none">
                  FloraCure
                </span>
                <span className="text-[10px] uppercase tracking-widest font-bold text-[#A8CDB4] mt-1 block">
                  Botanical AI Platform
                </span>
              </div>
            </Link>

            <p className="text-xs sm:text-sm text-[#A8CDB4]/90 leading-relaxed max-w-sm">
              AI-powered medicinal plant identification, botanical health diagnostics, and personal herb garden care backed by verified taxonomic records.
            </p>

            <ul className="flex flex-wrap items-center gap-x-5 gap-y-2 pt-1 text-xs font-semibold">
              <li>
                <Link to="/" className="text-[#EDF5EF] hover:text-[#A8CDB4] transition-colors">
                  Home
                </Link>
              </li>
              <li>
                <Link to="/about" className="text-[#EDF5EF] hover:text-[#A8CDB4] transition-colors">
                  About Us
                </Link>
              </li>
              <li>
                <Link to="/mission" className="text-[#EDF5EF] hover:text-[#A8CDB4] transition-colors">
                  Our Mission
                </Link>
              </li>
            </ul>
          </div>

          {/* Columns 2 to 5 — Explore, Plant Care, Support, Legal */}
          {FOOTER_COLUMNS.map((col) => (
            <div key={col.title} className="lg:col-span-2 space-y-3.5">
              <h3 className="text-xs font-extrabold uppercase tracking-widest text-[#A8CDB4]">
                {col.title}
              </h3>
              <ul className="space-y-2.5 text-xs sm:text-sm">
                {col.links.map((item) => (
                  <li key={item.to + item.label}>
                    <Link
                      to={item.to}
                      className="inline-flex items-center gap-1 text-[#EDF5EF]/85 hover:text-white transition-colors group"
                    >
                      <span>{item.label}</span>
                      <ArrowUpRight className="w-3 h-3 opacity-0 -translate-y-0.5 group-hover:opacity-80 transition-all text-[#A8CDB4]" />
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        {/* Bottom Copyright & Botanical Scope Bar */}
        <div className="mt-10 pt-6 border-t border-white/15 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-xs text-[#A8CDB4]/85">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <span className="font-semibold text-white">Copyright &copy; 2026 FloraCure.</span>
            <span>All Rights Reserved.</span>
          </div>

          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/8 border border-white/15 text-[11px] text-[#EDF5EF]/90">
            <ShieldCheck className="w-3.5 h-3.5 text-[#A8CDB4] flex-shrink-0" />
            <span>Plant Health &amp; Botanical Education • MobileNetV3 40-Class + 60-Species Catalog</span>
          </div>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
