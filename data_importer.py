import pandas as pd
import mysql.connector
import json
import matplotlib.pyplot as plt
import seaborn as sns
import re
from mysql.connector import Error

# =================================================================
# BAGIAN 1: FUNGSI UTILITAS (JSON & KONEKSI DB)
# =================================================================

def load_config(file_path='config.json'):
    """Memuat konfigurasi database dan file dari file JSON."""
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: File konfigurasi '{file_path}' tidak ditemukan.")
        return None
    except json.JSONDecodeError:
        print(f"❌ Error: Format JSON di '{file_path}' tidak valid.")
        return None

def create_db_connection(config):
    """Membuat koneksi ke database MySQL."""
    try:
        conn = mysql.connector.connect(
            host=config['mysql']['host'],
            user=config['mysql']['user'],
            password=config['mysql']['password'],
            database=config['mysql']['database']
        )
        if conn.is_connected():
            print("\n✅ Koneksi ke MySQL berhasil!")
            return conn
    except Error as e:
        print(f"\n❌ Error saat menghubungkan ke MySQL. Pastikan server berjalan: {e}")
        return None

# =================================================================
# BAGIAN 2: DATA PREPROCESSING (NORMALISASI)
# =================================================================

def preprocess_data(file_path):
    """Membaca CSV, membersihkan nama kolom, dan mengembalikan DataFrame."""
    try:
        df = pd.read_csv(file_path)
        
        # Normalisasi nama kolom:
        # 1. Mengganti spasi dengan underscore
        # 2. Menghapus karakter non-alfanumerik atau non-underscore
        def clean_col_name(col):
            col = col.replace(' ', '_')
            col = re.sub(r'[^\w]+', '', col) # Hapus karakter seperti %, (, )
            return col
            
        df.columns = [clean_col_name(col) for col in df.columns]
        
        print(f"\n✅ Data CSV berhasil dimuat. {len(df)} baris ditemukan.")
        print("✅ Nama kolom telah dinormalisasi untuk database.")
        
        return df
    except FileNotFoundError:
        print(f"\n❌ Error: File data '{file_path}' tidak ditemukan.")
        return None

# =================================================================
# BAGIAN 3: ANALISIS DAN VISUALISASI DATA
# =================================================================

def analyze_and_visualize_data(df):
    """Melakukan analisis deskriptif dan menghasilkan grafik utama."""
    print("\n--- Memulai Analisis dan Visualisasi Data ---")
    
    # Mengatur gaya visualisasi
    sns.set_style("whitegrid")

    # --- Grafik 1: Distribusi Nilai (Grade) ---
    plt.figure(figsize=(8, 5))
    grade_order = ['A', 'B', 'C', 'D', 'F']
    sns.countplot(data=df, x='Grade', order=grade_order, palette='cividis')
    plt.title('1. Distribusi Jumlah Siswa Berdasarkan Grade', fontsize=14)
    plt.xlabel('Grade', fontsize=12)
    plt.ylabel('Jumlah Siswa', fontsize=12)
    plt.savefig('visualisasi_1_grade_distribution.png')
    plt.close()
    print("✅ Grafik 'visualisasi_1_grade_distribution.png' berhasil disimpan.")

    # --- Grafik 2: Distribusi Total Score ---
    plt.figure(figsize=(10, 6))
    sns.histplot(df['Total_Score'], kde=True, bins=25, color='teal')
    plt.title('2. Distribusi Total Score Siswa', fontsize=14)
    plt.xlabel('Total Score', fontsize=12)
    plt.ylabel('Frekuensi', fontsize=12)
    plt.axvline(df['Total_Score'].mean(), color='red', linestyle='--', label=f'Rata-rata: {df["Total_Score"].mean():.2f}')
    plt.legend()
    plt.savefig('visualisasi_2_total_score_distribution.png')
    plt.close()
    print("✅ Grafik 'visualisasi_2_total_score_distribution.png' berhasil disimpan.")

    # --- Grafik 3: Box Plot Score Berdasarkan Departemen ---
    plt.figure(figsize=(12, 6))
    sns.boxplot(data=df, x='Department', y='Total_Score', palette='Set2')
    plt.title('3. Sebaran Total Score Berdasarkan Departemen', fontsize=14)
    plt.xlabel('Departemen', fontsize=12)
    plt.ylabel('Total Score', fontsize=12)
    plt.savefig('visualisasi_3_score_by_department.png')
    plt.close()
    print("✅ Grafik 'visualisasi_3_score_by_department.png' berhasil disimpan.")
    
    # --- Grafik 4: Korelasi Jam Belajar vs Total Score (Scatter Plot) ---
    plt.figure(figsize=(10, 6))
    sns.scatterplot(data=df, x='Study_Hours_per_Week', y='Total_Score', hue='Grade', palette='coolwarm', alpha=0.6)
    plt.title('4. Korelasi Jam Belajar vs Total Score (Dikelompokkan Berdasarkan Grade)', fontsize=14)
    plt.xlabel('Jam Belajar per Minggu', fontsize=12)
    plt.ylabel('Total Score', fontsize=12)
    plt.savefig('visualisasi_4_study_hours_correlation.png')
    plt.close()
    print("✅ Grafik 'visualisasi_4_study_hours_correlation.png' berhasil disimpan.")

    print("--- Analisis Visual Selesai ---")

# =================================================================
# BAGIAN 4: IMPOR DATA KE MYSQL
# =================================================================

def create_table(conn, df, table_name):
    """Membuat tabel di database MySQL berdasarkan struktur DataFrame."""
    cursor = conn.cursor()
    
    # Membuat skema kolom SQL
    sql_cols = []
    for col, dtype in zip(df.columns, df.dtypes):
        # Tipe data mapping
        if dtype == 'object':
            sql_type = 'VARCHAR(255)'
        elif dtype == 'int64':
            sql_type = 'INT'
        elif dtype == 'float64':
            sql_type = 'FLOAT'
        
        # Menetapkan Student_ID sebagai Primary Key
        if col == 'Student_ID':
            sql_type += ' PRIMARY KEY'
            
        sql_cols.append(f"`{col}` {sql_type}")
    
    sql_create_table = f"DROP TABLE IF EXISTS {table_name}"
    cursor.execute(sql_create_table) # Hapus tabel lama jika ada
    
    sql_create_table = f"CREATE TABLE {table_name} ({', '.join(sql_cols)})"
    
    try:
        cursor.execute(sql_create_table)
        conn.commit()
        print(f"\n✅ Tabel '{table_name}' berhasil dibuat di MySQL.")
    except Error as e:
        print(f"\n❌ Error saat membuat tabel di MySQL: {e}")
        conn.rollback()
        
def import_data_to_mysql(df, conn, table_name):
    """Mengimpor data dari DataFrame ke tabel MySQL."""
    cursor = conn.cursor()
    
    # Membuat query INSERT
    cols = ', '.join([f"`{c}`" for c in df.columns])
    placeholders = ', '.join(['%s'] * len(df.columns))
    sql_insert = f"INSERT INTO {table_name} ({cols}) VALUES ({placeholders})"
    
    # Mengkonversi DataFrame menjadi list of tuples
    data_to_insert = [tuple(row) for row in df.values]
    
    try:
        # Menggunakan executemany untuk impor data yang cepat
        cursor.executemany(sql_insert, data_to_insert)
        conn.commit()
        print(f"✅ {cursor.rowcount} baris berhasil diimpor ke tabel '{table_name}'.")
    except Error as e:
        print(f"\n❌ Error saat mengimpor data ke MySQL: {e}")
        conn.rollback()
    finally:
        cursor.close()

# =================================================================
# BAGIAN 5: BLOK EKSEKUSI UTAMA
# =================================================================

if __name__ == '__main__':
    # 1. Muat Konfigurasi
    config = load_config()
    if not config:
        exit()

    # 2. Preprocess Data
    df = preprocess_data(config['data_file'])
    if df is None:
        exit()

    # 3. Lakukan Analisis dan Visualisasi
    analyze_and_visualize_data(df)

    # 4. Buat Koneksi Database
    conn = create_db_connection(config)
    if conn is None:
        print("\nImpor ke MySQL dilewati karena koneksi database gagal.")
        exit()
        
    try:
        # 5. Buat Tabel
        create_table(conn, df, config['table_name'])
        
        # 6. Impor Data
        import_data_to_mysql(df, conn, config['table_name'])

    finally:
        # 7. Tutup Koneksi
        if conn and conn.is_connected():
            conn.close()
            print("\nKoneksi MySQL ditutup.")