#!/usr/bin/env python3
"""
Test script za Excel-like funkcije i generisanje tabela
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from llm6_combined import (
    excel_min, excel_max, excel_avg, excel_count, excel_sum,
    excel_power, excel_sqrt, excel_round, excel_concatenate,
    excel_if_condition, excel_vlookup, excel_group_by,
    generate_table_from_description, create_table_from_sql,
    generate_sample_data, analyze_table_structure
)
import pandas as pd
import numpy as np

def test_excel_functions():
    """Testira Excel-like funkcije sa test podacima."""
    print("=== TESTIRANJE EXCEL-LIKE FUNKCIJA ===\n")
    
    # Kreiraj test podatke
    test_data = pd.DataFrame({
        'id': [1, 2, 3, 4, 5],
        'ime': ['Ana', 'Boris', 'Ceca', 'Dragan', 'Elena'],
        'godine': [25, 30, 35, 28, 32],
        'plata': [50000, 60000, 70000, 55000, 65000],
        'grad': ['Beograd', 'Novi Sad', 'Beograd', 'Niš', 'Novi Sad'],
        'aktivan': [True, True, False, True, False]
    })
    
    print("Test podaci:")
    print(test_data)
    print("\n" + "="*50 + "\n")
    
    # Test MIN funkcije
    print("1. MIN funkcija:")
    result = excel_min(test_data, 'plata')
    print(result)
    print()
    
    # Test MAX funkcije
    print("2. MAX funkcija:")
    result = excel_max(test_data, 'godine')
    print(result)
    print()
    
    # Test AVG funkcije
    print("3. AVG funkcija:")
    result = excel_avg(test_data, 'plata')
    print(result)
    print()
    
    # Test COUNT funkcije
    print("4. COUNT funkcija:")
    result = excel_count(test_data, 'grad')
    print(result)
    result = excel_count(test_data)
    print(result)
    print()
    
    # Test SUM funkcije
    print("5. SUM funkcija:")
    result = excel_sum(test_data, 'plata')
    print(result)
    print()
    
    # Test POWER funkcije
    print("6. POWER funkcija:")
    result = excel_power(test_data, 'godine', 2)
    print(result)
    print()
    
    # Test SQRT funkcije
    print("7. SQRT funkcija:")
    result = excel_sqrt(test_data, 'plata')
    print(result)
    print()
    
    # Test ROUND funkcije
    print("8. ROUND funkcija:")
    result = excel_round(test_data, 'plata', -3)  # Zaokruži na hiljade
    print(result)
    print()
    
    # Test CONCATENATE funkcije
    print("9. CONCATENATE funkcija:")
    result = excel_concatenate(test_data, ['ime', 'grad'], ' - ')
    print(result)
    print()
    
    # Test IF funkcije
    print("10. IF funkcija:")
    result = excel_if_condition(test_data, 'plata', 60000, 'Visoka', 'Niska')
    print(result)
    print()
    
    # Test VLOOKUP funkcije
    print("11. VLOOKUP funkcija:")
    result = excel_vlookup(test_data, 'ime', 'Ana', 'plata')
    print(result)
    print()
    
    # Test GROUP BY funkcije
    print("12. GROUP BY funkcija:")
    result = excel_group_by(test_data, 'grad', 'plata', 'avg')
    print(result)
    print()

def test_table_generation():
    """Testira generisanje tabela iz opisa."""
    print("=== TESTIRANJE GENERISANJA TABELA ===\n")
    
    # Test 1: Tabela za zaposlene
    print("1. Generisanje tabele za zaposlene:")
    description = "Tabela za zaposlene sa kolonama: ime (tekst), prezime (tekst), datum_rodjenja (datum), plata (decimal), email (tekst), aktivan (boolean)"
    result = generate_table_from_description(description)
    print(result)
    print("\n" + "="*50 + "\n")
    
    # Test 2: Tabela za proizvode
    print("2. Generisanje tabele za proizvode:")
    description = "Tabela za proizvode sa kolonama: naziv (tekst), kategorija (tekst), cena (decimal), kolicina_na_stanju (integer), datum_proizvodnje (datum)"
    result = generate_table_from_description(description)
    print(result)
    print("\n" + "="*50 + "\n")
    
    # Test 3: Tabela za porudžbine
    print("3. Generisanje tabele za porudžbine:")
    description = "Tabela za porudžbine sa kolonama: broj_porudzbine (tekst), datum_porudzbine (datum), kupac_id (integer), ukupan_iznos (decimal), status (tekst)"
    result = generate_table_from_description(description)
    print(result)
    print()

def test_advanced_queries():
    """Testira napredne upite sa Excel funkcijama."""
    print("=== TESTIRANJE NAPREDNIH UPITA ===\n")
    
    # Kreiraj kompleksnije test podatke
    sales_data = pd.DataFrame({
        'prodavac': ['Ana', 'Boris', 'Ceca', 'Dragan', 'Elena', 'Ana', 'Boris', 'Ceca'],
        'proizvod': ['Laptop', 'Telefon', 'Tablet', 'Laptop', 'Telefon', 'Tablet', 'Laptop', 'Telefon'],
        'kolicina': [5, 10, 3, 2, 8, 4, 7, 12],
        'cena': [1200, 800, 500, 1200, 800, 500, 1200, 800],
        'datum': ['2024-01-15', '2024-01-16', '2024-01-17', '2024-01-18', '2024-01-19', '2024-01-20', '2024-01-21', '2024-01-22']
    })
    
    print("Podaci o prodaji:")
    print(sales_data)
    print("\n" + "="*50 + "\n")
    
    # Analiza prodaje po prodavcu
    print("1. Analiza prodaje po prodavcu:")
    result = excel_group_by(sales_data, 'prodavac', 'kolicina', 'sum')
    print(result)
    print()
    
    # Prosečna cena po proizvodu
    print("2. Prosečna cena po proizvodu:")
    result = excel_group_by(sales_data, 'proizvod', 'cena', 'avg')
    print(result)
    print()
    
    # Ukupan prihod po prodavcu
    print("3. Ukupan prihod po prodavcu:")
    # Prvo dodaj kolonu za ukupan prihod
    sales_data['ukupan_prihod'] = sales_data['kolicina'] * sales_data['cena']
    result = excel_group_by(sales_data, 'prodavac', 'ukupan_prihod', 'sum')
    print(result)
    print()
    
    # Najbolji prodavac (po količini)
    print("4. Najbolji prodavac (po količini):")
    result = excel_group_by(sales_data, 'prodavac', 'kolicina', 'sum')
    print(result)
    print()
    
    # Statistike cena
    print("5. Statistike cena:")
    print(f"Minimalna cena: {excel_min(sales_data, 'cena')}")
    print(f"Maksimalna cena: {excel_max(sales_data, 'cena')}")
    print(f"Prosečna cena: {excel_avg(sales_data, 'cena')}")
    print()

def main():
    """Glavna funkcija za testiranje."""
    print("🚀 POKRETANJE TESTOVA ZA EXCEL-LIKE FUNKCIJE I GENERISANJE TABELA\n")
    
    try:
        # Test Excel funkcije
        test_excel_functions()
        
        # Test generisanje tabela
        test_table_generation()
        
        # Test napredni upiti
        test_advanced_queries()
        
        print("✅ SVI TESTOVI USPEŠNO ZAVRŠENI!")
        
    except Exception as e:
        print(f"❌ Greška pri testiranju: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

