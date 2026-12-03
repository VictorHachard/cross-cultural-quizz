# Quiz — Cross-cultural negotiation

Petit quiz web (une page, sans dépendance) pour réviser le cours
« Cross-cultural negotiation : Trade and negotiation between cultures » (HEH Mons, 2026-2027).

**En ligne : https://victorhachard.github.io/cross-cultural-quizz/**

- **192 questions** couvrant les 607 slides, réparties en 12 chapitres (globalisation, high / low context,
  status-time-action, religion, gender, trust-face-guanxi, silent language, culture, Hofstede, Lewis,
  négociation, Wursten).
- **QCM** : 4 propositions mélangées, une seule bonne réponse, explication après chaque question.
- **Réponse libre** : mode flashcard, tu réponds puis tu compares à la correction.
- **Fiche de révision** : toutes les questions/réponses sur une page, réponses masquables.
- **Longueur au choix** : examen blanc (20), entraînement (50), long (100), marathon (tout).
- **Filtre par chapitre** : un clic isole un chapitre, les suivants s'ajoutent.
- L'ordre des questions **et** celui des propositions changent à chaque partie.
- Écran de résultat avec le score par chapitre, la liste des questions ratées et leur explication.
- Bouton « refaire seulement les ratées ».

Les questions sont en anglais (comme les slides et l'examen), les explications en français.
Elles sont dans [`questions.js`](questions.js) : `c` thème, `q` question, `a` bonne réponse,
`o` les 3 leurres, `e` l'explication.

[`synthese.html`](synthese.html) est la synthèse complète du cours (scénarios, fiche « les pays dans
les cases », flashcards), liée depuis l'accueil.

Ouvrir `index.html` dans un navigateur, ou via GitHub Pages.

Le PDF des slides du prof reste hors dépôt (voir `.gitignore`).

## Vidéo

[`video.html`](video.html) lit `video/cours.mp4` : tout le cours en 16 minutes (36 slides illustrées, voix de synthèse, éléments qui apparaissent au fil de la voix),
avec accès direct par chapitre. Elle est fabriquée par [`tools/build_video.py`](tools/build_video.py)
à partir du contenu de [`tools/slides.py`](tools/slides.py) (slides HTML rendues par Edge headless, voix `edge-tts`, montage ffmpeg) :

    pip install edge-tts
    python tools/build_video.py <dossier_de_travail>
