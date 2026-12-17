# FloraCure v2.1 Visual Evidence Screenshots

This directory contains only current, verified screenshots of the redesigned **Premium Modern Green Glass** FloraCure v2.1 interface captured against an active local backend + production build at 2x Retina DPI.

## Folder Structure

```text
docs/screenshots/
├── auth/
│   └── login.png                  # Sign-in page (1280x800)
├── desktop/                       # Desktop views (1440x900 @ 2x)
│   ├── dashboard.png              # Main botanical dashboard
│   ├── identify.png               # Plant identification studio
│   ├── herbs.png                  # Botanical library grid
│   ├── disease_guidance.png       # Plant pathology & health guidance
│   ├── assistant.png              # Authenticated AI botanical assistant
│   ├── garden.png                 # Authenticated personal herb garden
│   └── admin.png                  # Authenticated administrator governance panel
├── tablet/                        # Tablet views (768x1024 @ 2x)
│   └── dashboard.png              # Tablet responsive dashboard
├── mobile/                        # Mobile views (390x844 @ 2x)
│   ├── dashboard.png              # Mobile responsive dashboard
│   └── admin.png                  # Mobile responsive admin panel
└── README.md
```

## Screenshot Audit Notes

- All 22 prior pre-redesign screenshots (`docs/screenshots/*.png` and `docs/screenshots/phase7/*.png`) were removed after inspecting each image:
  - 19 showed the superseded pre-redesign UI (or exposed internal development labels/overflow).
  - 3 (`desktop_herb_drawer.png`, `phase7/desktop_assistant.png`, and `phase7/tablet_garden.png`) were broken captures showing the wrong page (`/login` or flat dashboard).
- Application runtime assets (`frontend/public/herbs/*.jpg`, `frontend/public/leaf.svg`), `uploads/`, and dataset images under `datasets/` remain completely untouched.
