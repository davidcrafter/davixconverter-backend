from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os, tempfile, subprocess, shutil

app = Flask(__name__)
CORS(app)  # allows your website to talk to this server

UPLOAD_FOLDER = tempfile.gettempdir()

# ─── HELPER: run LibreOffice conversion ───────────────────────────────────
def libreoffice_convert(input_path, output_format, output_dir):
    """Uses LibreOffice to convert files. Works for DOCX↔PDF, XLSX→PDF, PPT→PDF"""
    cmd = [
        '/Applications/LibreOffice.app/Contents/MacOS/soffice',
        '--headless',
        '--convert-to', output_format,
        '--outdir', output_dir,
        input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise Exception(f'LibreOffice error: {result.stderr}')
    # find output file
    base = os.path.splitext(os.path.basename(input_path))[0]
    out_file = os.path.join(output_dir, f'{base}.{output_format}')
    if not os.path.exists(out_file):
        raise Exception(f'Output file not found: {out_file}')
    return out_file


# ─── ROUTE: DOCX → PDF ────────────────────────────────────────────────────
@app.route('/convert/docx-to-pdf', methods=['POST'])
def docx_to_pdf():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    tmp_dir = tempfile.mkdtemp()
    try:
        input_path = os.path.join(tmp_dir, file.filename)
        file.save(input_path)
        output_path = libreoffice_convert(input_path, 'pdf', tmp_dir)
        return send_file(output_path, as_attachment=True,
                         download_name=file.filename.replace('.docx', '.pdf').replace('.doc', '.pdf'),
                         mimetype='application/pdf')
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ─── ROUTE: PDF → DOCX ────────────────────────────────────────────────────
@app.route('/convert/pdf-to-docx', methods=['POST'])
def pdf_to_docx():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    tmp_dir = tempfile.mkdtemp()
    try:
        input_path = os.path.join(tmp_dir, file.filename)
        file.save(input_path)
        output_path = os.path.join(tmp_dir, file.filename.replace('.pdf', '.docx'))
        # Use pdf2docx for accurate conversion
        from pdf2docx import Converter
        cv = Converter(input_path)
        cv.convert(output_path, start=0, end=None)
        cv.close()
        return send_file(output_path, as_attachment=True,
                         download_name=os.path.basename(output_path),
                         mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ─── ROUTE: TXT → PDF ─────────────────────────────────────────────────────
@app.route('/convert/txt-to-pdf', methods=['POST'])
def txt_to_pdf():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    tmp_dir = tempfile.mkdtemp()
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.units import cm

        text = file.read().decode('utf-8', errors='replace')
        output_path = os.path.join(tmp_dir, file.filename.replace('.txt', '.pdf'))

        doc = SimpleDocTemplate(output_path, pagesize=A4,
                                rightMargin=2*cm, leftMargin=2*cm,
                                topMargin=2*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        story = []
        for line in text.split('\n'):
            if line.strip():
                story.append(Paragraph(line.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'), styles['Normal']))
            else:
                story.append(Spacer(1, 0.3*cm))
        doc.build(story)

        return send_file(output_path, as_attachment=True,
                         download_name=os.path.basename(output_path),
                         mimetype='application/pdf')
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ─── ROUTE: XLSX → PDF ────────────────────────────────────────────────────
@app.route('/convert/xlsx-to-pdf', methods=['POST'])
def xlsx_to_pdf():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    tmp_dir = tempfile.mkdtemp()
    try:
        input_path = os.path.join(tmp_dir, file.filename)
        file.save(input_path)
        output_path = libreoffice_convert(input_path, 'pdf', tmp_dir)
        return send_file(output_path, as_attachment=True,
                         download_name=file.filename.replace('.xlsx','.pdf').replace('.xls','.pdf'),
                         mimetype='application/pdf')
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ─── ROUTE: PDF → TXT ─────────────────────────────────────────────────────
@app.route('/convert/pdf-to-txt', methods=['POST'])
def pdf_to_txt():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    tmp_dir = tempfile.mkdtemp()
    try:
        import pdfplumber
        input_path = os.path.join(tmp_dir, file.filename)
        file.save(input_path)
        text = ''
        with pdfplumber.open(input_path) as pdf:
            for page in pdf.pages:
                text += (page.extract_text() or '') + '\n\n'
        output_path = os.path.join(tmp_dir, file.filename.replace('.pdf', '.txt'))
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(text.strip())
        return send_file(output_path, as_attachment=True,
                         download_name=os.path.basename(output_path),
                         mimetype='text/plain')
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ─── HEALTH CHECK ─────────────────────────────────────────────────────────
@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'DavixConverter backend is running ✅'})


if __name__ == '__main__':
    print("✅ DavixConverter backend starting on http://localhost:5000")
    app.run(debug=False, host='0.0.0.0', port=5000)
