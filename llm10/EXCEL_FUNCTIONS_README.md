# Excel-Like Functions and Table Generation Features

## 📊 Pregled

Dodali smo nove alate koji omogućavaju:
1. **Excel-like funkcije** - matematičke i logičke funkcije slične Excel-u
2. **Generisanje tabela** - kreiranje tabela u bazi na osnovu opisa
3. **Napredne analize** - grupisanje i agregaciju podataka

## 🎯 Excel-Like Funkcije

### Osnovne matematičke funkcije

#### MIN - Minimalna vrednost
```python
# Primer: Koji je kupac sa najmanje otkupljene robe?
Excel MIN column: kolicina table_name: prodaja_zapis
```

#### MAX - Maksimalna vrednost
```python
# Primer: Koji je kupac sa najviše otkupljene robe?
Excel MAX column: kolicina table_name: prodaja_zapis
```

#### AVG - Prosečna vrednost
```python
# Primer: Kolika je prosečna količina otkupljene robe?
Excel AVG column: kolicina table_name: prodaja_zapis
```

#### COUNT - Brojanje
```python
# Primer: Koliko ima različitih kupaca?
Excel COUNT column: komitent_id table_name: prodaja_zapis

# Ili broj svih redova
Excel COUNT table_name: prodaja_zapis
```

#### SUM - Suma
```python
# Primer: Kolika je ukupna količina otkupljene robe?
Excel SUM column: kolicina table_name: prodaja_zapis
```

### Napredne matematičke funkcije

#### POWER - Stepenovanje
```python
# Primer: Kvadrat količine robe
Excel POWER column: kolicina exponent: 2 table_name: prodaja_zapis
```

#### SQRT - Kvadratni koren
```python
# Primer: Kvadratni koren cene
Excel SQRT column: cena table_name: proizvodi
```

#### ROUND - Zaokruživanje
```python
# Primer: Zaokruži cenu na 2 decimale
Excel ROUND column: cena decimals: 2 table_name: proizvodi
```

### String funkcije

#### CONCATENATE - Spajanje teksta
```python
# Primer: Spoji ime i grad kupca
Excel CONCATENATE columns: ime,grad separator: " - " table_name: kupci
```

### Logičke funkcije

#### IF - Uslovna logika
```python
# Primer: Oznaci visoke i niske cene
Excel IF condition_column: cena condition_value: 1000 true_value: "Visoka" false_value: "Niska" table_name: proizvodi
```

#### VLOOKUP - Vertikalna pretraga
```python
# Primer: Pronađi cenu proizvoda po ID-u
Excel VLOOKUP lookup_column: proizvod_id lookup_value: 1 return_column: cena table_name: proizvodi
```

### Agregacione funkcije

#### GROUP BY - Grupisanje podataka
```python
# Primer: Ukupna prodaja po prodavcu
Excel GROUP BY group_column: prodavac agg_column: kolicina agg_function: sum table_name: prodaja_zapis

# Primer: Prosečna cena po kategoriji
Excel GROUP BY group_column: kategorija agg_column: cena agg_function: avg table_name: proizvodi

# Primer: Broj proizvoda po kategoriji
Excel GROUP BY group_column: kategorija agg_column: id agg_function: count table_name: proizvodi
```

## 🗄️ Generisanje Tabela

### Generisanje iz opisa
```python
# Primer: Kreiraj tabelu za zaposlene
Generiši tabelu iz opisa description: "Tabela za zaposlene sa kolonama: ime (tekst), prezime (tekst), datum_rodjenja (datum), plata (decimal), email (tekst), aktivan (boolean)"
```

### Kreiranje iz SQL koda
```python
# Primer: Kreiraj tabelu direktno iz SQL-a
Kreiraj tabelu iz SQL sql_code: "CREATE TABLE zaposleni (id SERIAL PRIMARY KEY, ime VARCHAR(100) NOT NULL, plata DECIMAL(10,2));"
```

### Generisanje test podataka
```python
# Primer: Generiši 20 test redova
Generiši test podatke table_name: zaposleni num_rows: 20
```

### Analiza strukture tabele
```python
# Primer: Analiziraj postojeću tabelu
Analiziraj strukturu tabele table_name: prodaja_zapis
```

## 📈 Primeri Korišćenja

### 1. Analiza prodaje
```python
# Koji je kupac sa najviše otkupljene robe?
Excel MAX column: kolicina table_name: prodaja_zapis

# Ukupna prodaja po kupcu
Excel GROUP BY group_column: komitent_id agg_column: kolicina agg_function: sum table_name: prodaja_zapis

# Prosečna količina po magacinu
Excel GROUP BY group_column: magacin_id agg_column: kolicina agg_function: avg table_name: prodaja_zapis
```

### 2. Finansijska analiza
```python
# Ukupan prihod (količina * cena)
Excel SUM column: ukupan_prihod table_name: prodaja_zapis

# Najviša cena proizvoda
Excel MAX column: cena table_name: proizvodi

# Prosečna cena po kategoriji
Excel GROUP BY group_column: kategorija agg_column: cena agg_function: avg table_name: proizvodi
```

### 3. Kreiranje novih tabela
```python
# Kreiraj tabelu za fakture
Generiši tabelu iz opisa description: "Tabela za fakture sa kolonama: broj_fakture (tekst), datum_izdavanja (datum), kupac_id (integer), ukupan_iznos (decimal), status_placanja (tekst)"

# Generiši test podatke
Generiši test podatke table_name: fakture num_rows: 50
```

## 🔧 Tehnički detalji

### Podržani tipovi podataka
- **VARCHAR/TEXT** - tekstualni podaci
- **INTEGER** - celi brojevi
- **DECIMAL** - decimalni brojevi
- **DATE** - datumi
- **BOOLEAN** - logičke vrednosti

### Podržane agregacione funkcije
- **sum** - suma
- **avg** - prosečna vrednost
- **count** - brojanje
- **min** - minimalna vrednost
- **max** - maksimalna vrednost

### Parametri funkcija
Sve funkcije podržavaju opcioni parametar `table_name:` za specificiranje tabele. Ako nije naveden, koristi se default tabela `prodaja_zapis`.

## 🚀 Pokretanje testova

Da testirate nove funkcionalnosti, pokrenite:

```bash
cd llm10
python test_excel_functions.py
```

## 📝 Napomene

1. **Performanse**: Funkcije rade sa ograničenim brojem redova (default 100) za optimalne performanse
2. **Greške**: Sve funkcije vraćaju jasne poruke o greškama
3. **Kompatibilnost**: Funkcije rade sa postojećim tabelama u bazi
4. **Proširivost**: Lako se mogu dodati nove Excel funkcije

## 🎯 Buduća poboljšanja

- [ ] Dodavanje više Excel funkcija (VLOOKUP, HLOOKUP, INDEX, MATCH)
- [ ] Podrška za kompleksnije formule
- [ ] Caching rezultata za bolje performanse
- [ ] Export rezultata u Excel format
- [ ] Vizuelizacija rezultata agregacije

