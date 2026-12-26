# Vie Boutique

Prépare la journée d'une boutique (accueil, pauses, tâches) à partir d'un tableau de service (PDF ou capture d'écran).

- `index.html` : l'outil. Le fichier est lu dans le navigateur, il n'est jamais envoyé.
- `manifest.webmanifest`, `icons/`, `sw.js` : pour l'installer comme une appli sur téléphone.
- `pdf.min.js`, `pdf.worker.min.js` : pdf.js 3.11.174 (Mozilla, licence Apache 2.0), pour lire le PDF.

- `ocr/` : Tesseract.js 5.1.1 et ses données de langue (licence Apache 2.0), pour lire les captures d'écran. Tout se passe dans le navigateur.

Aucune donnée d'équipe ne doit être ajoutée dans ce dossier : ni tableau de service, ni prénoms.
Pour débrancher l'outil, il suffit de supprimer `index.html` : le lanceur affiche alors « Momentanément hors service ».
