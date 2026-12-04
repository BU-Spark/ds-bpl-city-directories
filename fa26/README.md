# Fall 2026 · Boston directory workflow

Read the stages in order:

1. **[IA source acquisition](data_acquisition/README.md).** Katherine's original API notebook records downloading IA text and the scan archive. The production source module retrieves individual pages from the same official items using checked-in manifests.
2. **[Model comparison and evaluation](model_comparison/README.md).** Five OCR engines were run on printed pages 161–167. Katherine's notebook compares their text and the Internet Archive baseline against [manual GT](data/ground_truth/ground_truth_161_167.csv). The team selected Tesseract for production.
3. **[Production OCR](ocr/README.md).** One runner uses separate manifests and batch plans for Volume 1 (1,371 selected physical pages, 14 batches) and Volume 2 (566 pages, six batches). It writes native captures, accepted rows and quarantined rows.
4. **[Normalization](normalization/README.md).** Apply the same script separately to each main and quarantine batch CSV, keeping audit columns.
5. **[Published results](results/README.md).** Both volumes use the same 20-column schema and batch naming.
6. **[Volume 1 geocoding](geocoding_vol1/README.md).** An optional Census/SAM
   workflow generates present-day address-match candidates and map outputs;
   candidates are not historically verified.

The comparison CSV has six columns and contains multiple OCR engines. Production
batch `lines.csv` files have 23 columns and one selected engine. Published
normalized CSVs have 20 columns. These are different stages and are not
interchangeable inputs.

The [root README](../README.md#historical-validation-and-exploratory-work) links
the validation and exploratory material kept on the original branches.

For more detailed documentation, please refer to this document: [Detailed Documentation](https://docs.google.com/document/d/1t6ciTxijsKGlA6t8NdoK4BJqlOQYpFw3hU8ZGy0KoRM/edit?tab=t.0)
