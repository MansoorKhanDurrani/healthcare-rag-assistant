import pikepdf

INPUT = "data/raw_pdfs/hiv_service_delivery.pdf"
OUTPUT = "data/raw_pdfs/hiv_service_delivery_repaired.pdf"

pdf = pikepdf.open(INPUT)
pdf.save(OUTPUT, fix_metadata_version=True)
pdf.close()

print("PDF repaired and saved as:", OUTPUT)