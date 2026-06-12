DEMO SCENARIO CSV FILES - Digital Twin Generator Project

Bu dosyalar hocanin gerçek datalarindan BAGIMSIZ olarak oluşturulmuş demo/senaryo dataloglaridir.
Ama kolon yapisi hocanin CSV formatıyla aynidir; bu yüzden mevcut pipeline ve dashboard ile direkt calisir.

Kullanim:
1) CSV dosyalarini proje klasorunde data/raw/ icine koy.
2) Dashboard'u calistir:
   python3 -m streamlit run dashboard.py
3) Sol menuden istedigin DEMO_*.CSV dosyasini sec.
4) Current row slider'ini sona dogru getir veya Auto replay ac.

Senaryolar:
- DEMO_00_start_stop_transient.CSV: start/stop, offline state ve gecici instabilite.
- DEMO_01_healthy_stable.CSV: saglikli/stabil calisma; anomaly beklenmez, RUL genelde not finite.
- DEMO_02_low_oil_pressure_failure.CSV: yag basinci kademeli duser; low/critical oil pressure ve RUL trendi gorulur.
- DEMO_03_high_coolant_temperature.CSV: sogutma suyu sicakligi artar; high/critical coolant temperature alarmi gorulur.
- DEMO_04_voltage_frequency_instability.CSV: frekans ve voltaj bozulur; electrical SoH duser.
- DEMO_05_phase_voltage_imbalance.CSV: faz gerilimleri arasinda dengesizlik olusur.
- DEMO_06_multiple_critical_faults.CSV: yag, sicaklik, frekans, voltaj, batarya ve faz dengesizligi birlikte bozulur; en kotu durum senaryosu.
- DEMO_07_low_battery_fault.CSV: batarya voltaji kademeli duser.

Not: Bu dosyalar gercek ariza kaydi degil, sistemin dashboard/anomaly/SoH/RUL kapasitesini gostermek icin uretilmis sentetik test senaryolaridir.
