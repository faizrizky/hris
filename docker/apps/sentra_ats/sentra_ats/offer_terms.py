"""Terms and Conditions offered on a Job Offer (Indonesian and English). HR edits the records; this is only the first text.

Basis: PP 35/2021 art. 12 (no probation in a fixed-term agreement; at most 3 months, not below minimum wage, in a
permanent one), Law 24/2009 art. 31 (Indonesian for agreements with Indonesian parties), Law 27/2022 (personal data).
The fields in braces are filled from the Job Offer when the terms are chosen.
"""

TERMS = {
	"Syarat dan Ketentuan Penawaran Kerja (Bahasa Indonesia)": """
<p>Penawaran ini disampaikan oleh <b>{{ company }}</b> kepada <b>{{ applicant_name }}</b> untuk posisi <b>{{ designation }}</b>, dengan syarat dan ketentuan sebagai berikut.</p>
<ol>
<li><b>Status hubungan kerja.</b> Status (Perjanjian Kerja Waktu Tertentu atau Waktu Tidak Tertentu), tanggal mulai bekerja, jangka waktu, dan tempat kerja ditetapkan dalam surat penawaran dan perjanjian kerja.</li>
<li><b>Masa percobaan.</b> Masa percobaan hanya berlaku bagi Perjanjian Kerja Waktu Tidak Tertentu, paling lama 3 (tiga) bulan, dengan upah tidak di bawah upah minimum yang berlaku. Perjanjian Kerja Waktu Tertentu tidak mensyaratkan masa percobaan.</li>
<li><b>Imbalan.</b> Upah, tunjangan, dan fasilitas sebagaimana tercantum dalam surat penawaran. Pajak Penghasilan Pasal 21 dipotong sesuai ketentuan perpajakan.</li>
<li><b>Jaminan sosial.</b> Karyawan diikutsertakan dalam BPJS Kesehatan dan BPJS Ketenagakerjaan sesuai peraturan perundang-undangan.</li>
<li><b>Waktu kerja, lembur, dan cuti.</b> Mengikuti peraturan perundang-undangan dan peraturan perusahaan atau perjanjian kerja bersama.</li>
<li><b>Kerahasiaan.</b> Karyawan wajib menjaga kerahasiaan informasi perusahaan, pelanggan, dan karyawan selama bekerja maupun setelah hubungan kerja berakhir.</li>
<li><b>Data pribadi.</b> Data pribadi diproses untuk keperluan rekrutmen dan hubungan kerja sesuai Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi.</li>
<li><b>Persyaratan sebelum mulai bekerja.</b> Penawaran ini bergantung pada hasil verifikasi dokumen, pemeriksaan latar belakang dengan persetujuan calon karyawan, dan pemeriksaan kesehatan apabila dipersyaratkan.</li>
<li><b>Masa berlaku penawaran.</b> Penawaran berlaku 7 (tujuh) hari kalender sejak tanggal surat, kecuali dinyatakan lain secara tertulis.</li>
<li><b>Hukum dan bahasa.</b> Ketentuan ini tunduk pada hukum Republik Indonesia. Apabila terdapat perbedaan penafsiran antara versi bahasa Indonesia dan bahasa asing, versi bahasa Indonesia yang berlaku.</li>
</ol>
""",
	"Job Offer Terms and Conditions (English)": """
<p>This offer is made by <b>{{ company }}</b> to <b>{{ applicant_name }}</b> for the position of <b>{{ designation }}</b>, on the following terms and conditions.</p>
<ol>
<li><b>Employment status.</b> The status (fixed-term or permanent employment agreement), start date, duration and place of work are stated in the offer letter and the employment agreement.</li>
<li><b>Probation.</b> Probation applies to permanent employment only, for no longer than 3 (three) months, at a wage not below the applicable minimum wage. A fixed-term agreement has no probation period.</li>
<li><b>Compensation.</b> Salary, allowances and benefits are as stated in the offer letter. Article 21 income tax is withheld as required by tax regulations.</li>
<li><b>Social security.</b> The employee is enrolled in BPJS Health and BPJS Employment as required by law.</li>
<li><b>Working hours, overtime and leave.</b> These follow the laws and regulations and the company regulation or collective labour agreement.</li>
<li><b>Confidentiality.</b> The employee keeps information about the company, its customers and its employees confidential, during and after employment.</li>
<li><b>Personal data.</b> Personal data is processed for recruitment and employment purposes under Law Number 27 of 2022 on Personal Data Protection.</li>
<li><b>Conditions before joining.</b> This offer depends on document verification, a background check with the candidate's consent, and a medical check where required.</li>
<li><b>Validity.</b> This offer is valid for 7 (seven) calendar days from the date of the letter, unless stated otherwise in writing.</li>
<li><b>Law and language.</b> These terms are governed by the laws of the Republic of Indonesia. If the Indonesian and foreign language versions differ, the Indonesian version prevails.</li>
</ol>
""",
}
