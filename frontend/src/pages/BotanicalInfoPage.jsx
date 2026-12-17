import React from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  Sprout,
  ShieldCheck,
  BookOpen,
  HelpCircle,
  ScanLine,
  MessageSquare,
  FileText,
  Scale,
  AlertTriangle,
  ArrowRight,
  Compass,
  HeartHandshake,
} from 'lucide-react';
import PageHeader from '../components/ui/PageHeader';
import Card, { CardHeader, CardTitle, CardContent } from '../components/ui/Card';
import Badge from '../components/ui/Badge';
import Button from '../components/ui/Button';

const INFO_CONTENT = {
  about: {
    title: 'About FloraCure',
    badge: 'Platform Overview',
    icon: Sprout,
    description:
      'FloraCure v2.1 combines deep learning leaf recognition, curated botanical taxonomy, plant pathology guidance, and personal garden care tracking.',
    sections: [
      {
        heading: 'Botanical Vision & Taxonomy',
        body: 'Our identification pipeline uses a MobileNetV3-Small neural network trained across 40 verified DIMPSAR medicinal plant classes, paired with a broader 60-species botanical library linked to GBIF and iNaturalist taxon keys.',
      },
      {
        heading: 'Plant Health Focus',
        body: 'FloraCure is designed to keep herbs and medicinal plants thriving—identifying leaf spot, powdery mildew, root rot, pests, and nutrient imbalances while organizing watering and care schedules.',
      },
    ],
    cta: { label: 'Explore Botanical Library', to: '/herbs' },
  },
  mission: {
    title: 'Our Botanical Mission',
    badge: 'Stewardship & Care',
    icon: Compass,
    description:
      'Empowering growers, students, and botanical enthusiasts with transparent, science-grounded plant care and species verification.',
    sections: [
      {
        heading: 'Accurate Species Recognition',
        body: 'We distinguish clearly between AI-supported classifier species (40 DIMPSAR classes) and reference-only botanical monographs (20 additional species) so users always know what the vision model supports.',
      },
      {
        heading: 'Sustainable Cultivation',
        body: 'Through personal herb garden logs, organic plant disease management, and verified specimen submissions, FloraCure encourages responsible cultivation and preservation of medicinal flora.',
      },
    ],
    cta: { label: 'Identify a Plant', to: '/identify' },
  },
  'plant-care': {
    title: 'Plant Care Guidance',
    badge: 'Horticulture',
    icon: Sprout,
    description:
      'Core watering, sunlight, drainage, and pruning practices to maintain healthy medicinal herbs indoors and outdoors.',
    sections: [
      {
        heading: 'Watering & Drainage',
        body: 'Check the top 2.5 to 5 cm of soil before watering. Overwatering and blocked drainage holes are the most frequent triggers of root rot across semi-woody and succulent herbs.',
      },
      {
        heading: 'Airflow, Light & Hygiene',
        body: 'Allow 20–30 cm spacing between containers, water directly at the soil line rather than overhead, and prune yellowing or spotted leaves early with sanitized shears.',
      },
    ],
    cta: { label: 'Open Disease Guidance', to: '/disease-guidance' },
  },
  contact: {
    title: 'Contact & Feedback',
    badge: 'Support',
    icon: HeartHandshake,
    description:
      'Submit plant specimens for curator review, explore platform guidance, or manage your account within FloraCure.',
    sections: [
      {
        heading: 'Community Specimen Submissions',
        body: 'Have a medicinal herb specimen or clear field photograph to contribute? Use the Submit a Specimen dialog in the Botanical Library so administrators can inspect and verify it.',
      },
      {
        heading: 'Interactive Troubleshooting',
        body: 'For instant assistance with plant symptoms, watering routines, or species comparisons, open the AI Botanical Assistant or consult the Plant Pathology & Health Guidance module.',
      },
    ],
    cta: { label: 'Submit a Specimen', to: '/herbs?submit=1' },
  },
  help: {
    title: 'Help & Support Center',
    badge: 'Platform Guide',
    icon: HelpCircle,
    description:
      'Step-by-step help for scanning leaves, managing your Personal Herb Garden, and configuring AI Assistant engines.',
    sections: [
      {
        heading: 'Getting Best Scan Accuracy',
        body: 'Upload a sharp JPG, PNG, or WEBP photo (max 5 MB) showing a single clear leaf against an uncluttered, evenly lit surface. Avoid heavy shadows or motion blur.',
      },
      {
        heading: 'Garden Schedules & Reminders',
        body: 'Add plants from the 60-species catalog in Personal Garden, then open any plant card to record watering/fertilizing logs and recurring reminder intervals.',
      },
    ],
    cta: { label: 'Open Plant Identification', to: '/identify' },
  },
  faqs: {
    title: 'Frequently Asked Questions',
    badge: 'FAQs',
    icon: MessageSquare,
    description:
      'Common questions about FloraCure’s 40-class vision classifier, 60-species catalog, plant health guidance, and AI assistant.',
    sections: [
      {
        heading: 'Why does the catalog list 60 herbs when the vision model identifies 40?',
        body: 'Forty species belong to the trained DIMPSAR MobileNetV3 classifier, while 20 additional species are curated as Botanical Reference records with full taxonomic metadata and monographs.',
      },
      {
        heading: 'Does FloraCure diagnose human medical conditions?',
        body: 'No. In FloraCure, “Cure” refers strictly to plant health—identifying herbs and helping address plant diseases such as leaf spot, powdery mildew, root rot, and nutrient stress.',
      },
      {
        heading: 'What happens if Gemini or Ollama is offline?',
        body: 'In Auto mode, the AI Botanical Assistant automatically falls back to the verified deterministic database engine so grounded botanical responses remain available.',
      },
    ],
    cta: { label: 'Try AI Assistant', to: '/assistant' },
  },
  privacy: {
    title: 'Privacy Policy',
    badge: 'Data Protection',
    icon: ShieldCheck,
    description:
      'How FloraCure handles account credentials, uploaded plant images, garden logs, and conversation history.',
    sections: [
      {
        heading: 'Authentication & Data Isolation',
        body: 'User passwords are hashed using Argon2id, sessions use short-lived JWT access tokens with revocable refresh tokens, and personal garden records, scan history, and chat sessions are strictly isolated per user.',
      },
      {
        heading: 'Uploaded Photographs & Preferences',
        body: 'Uploaded specimen and garden photographs are validated for format and size before storage. Interface preferences (theme, layout density, accessibility) are stored locally and synced for signed-in accounts.',
      },
    ],
    cta: { label: 'Manage Account Settings', to: '/settings' },
  },
  terms: {
    title: 'Terms of Service',
    badge: 'Usage Guidelines',
    icon: Scale,
    description:
      'Guidelines for using FloraCure’s botanical recognition, educational plant-care modules, and community submission features.',
    sections: [
      {
        heading: 'Educational & Horticultural Use',
        body: 'FloraCure tools are intended for botanical education, herbarium exploration, and personal garden tracking. Users remain responsible for verifying plant identities and environmental conditions.',
      },
      {
        heading: 'Community Contributions',
        body: 'Submitted plant photographs should be authentic field photos free of inappropriate content and are subject to administrator review before catalog integration.',
      },
    ],
    cta: { label: 'Explore Dashboard', to: '/' },
  },
  disclaimer: {
    title: 'Botanical & Safety Disclaimer',
    badge: 'Important Notice',
    icon: AlertTriangle,
    description:
      'Important scope boundaries regarding computer vision predictions, plant pathology guidance, and ethnobotanical records.',
    sections: [
      {
        heading: 'No Human Medical Advice',
        body: 'FloraCure focuses strictly on plant identification, plant health, and horticultural care. Traditional or ethnobotanical notes in the catalog are historical documentation—never medical prescriptions, dosages, or clinical guidance.',
      },
      {
        heading: 'Prediction Confidence & Look-Alikes',
        body: 'Automated MobileNetV3 species predictions can be affected by lighting, angle, or species outside the 40-class training set. Always verify key botanical traits carefully.',
      },
    ],
    cta: { label: 'View Disease Guidance', to: '/disease-guidance' },
  },
};

export default function BotanicalInfoPage({ topicKey = 'about' }) {
  const navigate = useNavigate();
  const data = INFO_CONTENT[topicKey] || INFO_CONTENT.about;
  const Icon = data.icon || FileText;

  return (
    <div className="space-y-6 max-w-4xl mx-auto pb-6">
      <PageHeader
        title={data.title}
        description={data.description}
        badge={<Badge variant="botanical">{data.badge}</Badge>}
        breadcrumbs={
          <>
            <Link to="/" className="hover:text-[#27834A]">Home</Link>
            <span>/</span>
            <span className="text-[#193529] dark:text-white font-semibold">{data.title}</span>
          </>
        }
      />

      <Card variant="emerald" className="p-5 sm:p-6 flex items-center gap-4">
        <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#174C35] to-[#27834A] text-white flex items-center justify-center flex-shrink-0 shadow-botanical">
          <Icon className="w-6 h-6 text-[#A8CDB4]" />
        </div>
        <p className="text-xs sm:text-sm text-[#193529] dark:text-botanical-100 leading-relaxed">
          {data.description}
        </p>
      </Card>

      <div className="space-y-4">
        {data.sections.map((sec) => (
          <Card key={sec.heading}>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">{sec.heading}</CardTitle>
            </CardHeader>
            <CardContent className="text-xs sm:text-sm text-[#718477] dark:text-sage-300 leading-relaxed">
              {sec.body}
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
        <Button variant="outline" onClick={() => navigate('/')}>
          Back to Dashboard
        </Button>
        {data.cta && (
          <Button icon={ArrowRight} iconPosition="right" onClick={() => navigate(data.cta.to)}>
            {data.cta.label}
          </Button>
        )}
      </div>
    </div>
  );
}
