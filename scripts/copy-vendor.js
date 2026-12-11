// Copies the PDF / Word reading libraries into app/vendor so the app works offline.
const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
const out = path.join(root, 'app', 'vendor');
fs.mkdirSync(out, { recursive: true });

const files = [
  ['pdfjs-dist/build/pdf.min.js', 'pdf.min.js'],
  ['pdfjs-dist/build/pdf.worker.min.js', 'pdf.worker.min.js'],
  ['mammoth/mammoth.browser.min.js', 'mammoth.browser.min.js'],
  ['jszip/dist/jszip.min.js', 'jszip.min.js'],
  ['docx-preview/dist/docx-preview.min.js', 'docx-preview.min.js']
];

for (const [from, to] of files) {
  const src = path.join(root, 'node_modules', from);
  if (fs.existsSync(src)) {
    fs.copyFileSync(src, path.join(out, to));
    console.log('  copied', to);
  } else {
    console.warn('  missing', from, '(the app will load it from the internet instead)');
  }
}
