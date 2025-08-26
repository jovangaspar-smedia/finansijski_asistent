# Finansijski Savetnik - Frontend

Moderan i funkcionalan frontend za Finansijski Savetnik aplikaciju, kreiran sa HTML, CSS, JavaScript i HTMX.

## 🎨 Dizajn

Frontend koristi jednostavan i moderan dizajn sa ograničenom paletom boja:
- **Plava** (`#3B82F6`) - primarna boja
- **Žuta** (`#F59E0B`) - sekundarna boja  
- **Crna** (`#1F2937`) - tekst i akcenti
- **Bela** (`#FFFFFF`) - pozadina
- **Svetlo siva** (`#F3F4F6`) - sekundarna pozadina

## 🚀 Funkcionalnosti

### 🔐 Autentifikacija
- **Prijava** - korisnici se mogu prijaviti sa email-om i lozinkom
- **Registracija** - novi korisnici se mogu registrovati
- **JWT Token** - sigurna autentifikacija sa JWT tokenima
- **Auto-login** - automatska prijava ako je token validan

### 💬 Chat sa AI
- **Real-time chat** - komunikacija sa AI asistentom
- **Konverzacije** - pregled prethodnih konverzacija
- **Nova konverzacija** - kreiranje novih tema za razgovor
- **Poruke** - istorija poruka u real-time

### 📄 Upravljanje Dokumentima
- **Upload** - podržava PDF, DOC, DOCX, TXT, CSV, Excel fajlove
- **Analiza** - AI analiza sadržaja dokumenata
- **Preuzimanje** - preuzimanje dokumenata
- **Brisanje** - uklanjanje dokumenata
- **Pretraga** - pretraga po sadržaju
- **Sažimanje** - automatsko sažimanje sadržaja
- **Ključne reči** - ekstrakcija ključnih reči

### 📊 Grafikoni
- **Kreiranje** - različiti tipovi grafikona (stubičasti, linijski, kružni, rasipni, histogram)
- **JSON podaci** - unos podataka u JSON formatu
- **Preuzimanje** - export grafikona
- **Brisanje** - uklanjanje grafikona

### 🧾 Fakture
- **Kreiranje** - kreiranje novih faktura
- **PDF export** - generisanje PDF faktura
- **Email slanje** - slanje faktura na email
- **Brisanje** - uklanjanje faktura

### 🤖 AI Agenti
- **Finansijski Savetnik** - opšti finansijski saveti
- **Analitičar Dokumenata** - analiza finansijskih dokumenata
- **Planer Budžeta** - kreiranje i upravljanje budžetom
- **Investicioni Savetnik** - preporuke za investiranje
- **Poreski Savetnik** - optimizacija poreskih obaveza
- **Procenitelj Rizika** - procena finansijskih rizika

## 🛠️ Tehnologije

- **HTML5** - struktura stranice
- **CSS3** - stilizacija i animacije
- **JavaScript (ES6+)** - interaktivnost i logika
- **HTMX** - dinamičke AJAX operacije
- **Chart.js** - kreiranje grafikona
- **Font Awesome** - ikonice

## 📁 Struktura Fajlova

```
frontend/
├── index.html          # Glavna HTML stranica
├── css/
│   └── style.css       # Glavni CSS fajl
├── js/
│   └── app.js          # Glavni JavaScript fajl
└── README.md           # Dokumentacija
```

## 🎯 Ključne Karakteristike

### Responsive Dizajn
- **Mobile-first** pristup
- **Adaptivni layout** za sve veličine ekrana
- **Touch-friendly** interfejs

### Performanse
- **Optimizovani CSS** - minimalan kod
- **Efikasan JavaScript** - modularna struktura
- **Brzo učitavanje** - optimizovani resursi

### Korisničko Iskustvo
- **Intuitivan interfejs** - lako korišćenje
- **Real-time feedback** - trenutne notifikacije
- **Smooth animacije** - prijatne tranzicije
- **Accessibility** - pristupačnost za sve korisnike

## 🔧 Instalacija i Pokretanje

1. **Klonirajte repozitorijum**
   ```bash
   git clone <repository-url>
   cd finansijski_savetnik_fastapi/frontend
   ```

2. **Pokrenite lokalni server**
   ```bash
   # Koristite bilo koji HTTP server
   python -m http.server 8080
   # ili
   npx serve .
   # ili
   php -S localhost:8080
   ```

3. **Otvorite u browseru**
   ```
   http://localhost:8080
   ```

## 🔗 Integracija sa Backend-om

Frontend je dizajniran da radi sa FastAPI backend-om:
- **API Base URL**: `http://localhost:8000/api/v1`
- **CORS** - podržava cross-origin zahteve
- **JWT Auth** - sigurna autentifikacija
- **HTMX** - dinamičke operacije

## 🎨 CSS Varijable

```css
:root {
    --primary-blue: #3B82F6;    /* Glavna plava boja */
    --dark-blue: #1E40AF;       /* Tamna plava */
    --yellow: #F59E0B;          /* Žuta boja */
    --dark-yellow: #D97706;     /* Tamna žuta */
    --black: #1F2937;           /* Crna boja */
    --light-gray: #F3F4F6;      /* Svetlo siva */
    --white: #FFFFFF;           /* Bela */
    --border-gray: #E5E7EB;     /* Siva za border */
}
```

## 📱 Responsive Breakpoints

- **Mobile**: < 768px
- **Tablet**: 768px - 1024px  
- **Desktop**: > 1024px

## 🔒 Sigurnost

- **JWT Token** - sigurna autentifikacija
- **HTTPS** - preporučeno za produkciju
- **Input Validation** - validacija na frontend-u
- **XSS Protection** - zaštita od XSS napada

## 🚀 Deployment

Frontend može biti deploy-ovan na bilo koji statički hosting:

- **Netlify**
- **Vercel** 
- **GitHub Pages**
- **AWS S3**
- **Nginx**

## 🤝 Doprinosi

1. Fork repozitorijuma
2. Kreirajte feature branch (`git checkout -b feature/amazing-feature`)
3. Commit promene (`git commit -m 'Add amazing feature'`)
4. Push na branch (`git push origin feature/amazing-feature`)
5. Otvorite Pull Request

## 📄 Licenca

Ovaj projekat je pod MIT licencom.

## 📞 Podrška

Za pitanja i podršku, kontaktirajte nas na:
- Email: support@finansijski-savetnik.com
- GitHub Issues: [Otvorite issue](https://github.com/username/finansijski_savetnik_fastapi/issues)

