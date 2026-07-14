import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import Config

def generate_donation_pdf(report_type, data_list, output_filename):
    """
    Generate a formatted PDF report for donations, NGOs, volunteers, or AI predictions.
    report_type: str ('Donations', 'NGOs', 'Volunteers', 'Predictions')
    data_list: list of dicts/rows containing tabular details to display
    """
    reports_dir = os.path.join(Config.BASE_DIR, 'reports')
    os.makedirs(reports_dir, exist_ok=True)
    pdf_path = os.path.join(reports_dir, output_filename)
    
    doc = SimpleDocTemplate(pdf_path, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    story = []
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#2E5BFF'), # Gradient dark blue primary
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'SubTitleStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#6B7280'),
        spaceAfter=25
    )
    
    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.whitesmoke,
        fontName='Helvetica-Bold'
    )
    
    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#1F2937')
    )
    
    # Header block
    story.append(Paragraph(f"AI-Powered Smart Food Donation System", title_style))
    story.append(Paragraph(f"System Performance & Audit Report - {report_type}", ParagraphStyle('MainSubtitle', parent=styles['Heading2'], fontSize=14, spaceAfter=5)))
    story.append(Paragraph(f"Generated automatically by the Antigravity Administrative Engine.", subtitle_style))
    story.append(Spacer(1, 10))
    
    # Check if we have data
    if not data_list:
        story.append(Paragraph("No records found for this reporting period.", styles['Normal']))
    else:
        # Define table headers based on report type
        if report_type == 'Donations':
            headers = ['ID', 'Food Item', 'Category', 'Qty (kg)', 'Remaining Life (hrs)', 'Priority', 'Status']
            col_widths = [30, 110, 80, 50, 95, 75, 75]
            table_data = [[Paragraph(h, table_header_style) for h in headers]]
            
            for row in data_list:
                table_data.append([
                    Paragraph(str(row.get('id', '')), table_cell_style),
                    Paragraph(str(row.get('food_name', '')), table_cell_style),
                    Paragraph(str(row.get('category', '')), table_cell_style),
                    Paragraph(f"{row.get('quantity', 0.0):.1f}", table_cell_style),
                    Paragraph(f"{row.get('shelf_life_hours', 0.0):.1f} hrs", table_cell_style),
                    Paragraph(str(row.get('priority', 'Low')), table_cell_style),
                    Paragraph(str(row.get('status', 'Pending')), table_cell_style)
                ])
                
        elif report_type == 'NGOs':
            headers = ['ID', 'NGO Name', 'Contact', 'Address', 'Capacity (kg)', 'Current Requests']
            col_widths = [35, 125, 80, 150, 65, 85]
            table_data = [[Paragraph(h, table_header_style) for h in headers]]
            
            for row in data_list:
                table_data.append([
                    Paragraph(str(row.get('id', '')), table_cell_style),
                    Paragraph(str(row.get('name', '')), table_cell_style),
                    Paragraph(str(row.get('contact', '')), table_cell_style),
                    Paragraph(str(row.get('address', '')), table_cell_style),
                    Paragraph(f"{row.get('capacity', 0.0):.1f}", table_cell_style),
                    Paragraph(str(row.get('current_requests', 'None')), table_cell_style)
                ])
                
        elif report_type == 'Volunteers':
            headers = ['ID', 'Name', 'Contact', 'Vehicle', 'Availability', 'Rating', 'Success Rate']
            col_widths = [35, 130, 90, 85, 85, 45, 70]
            table_data = [[Paragraph(h, table_header_style) for h in headers]]
            
            for row in data_list:
                table_data.append([
                    Paragraph(str(row.get('id', '')), table_cell_style),
                    Paragraph(str(row.get('name', '')), table_cell_style),
                    Paragraph(str(row.get('contact', '')), table_cell_style),
                    Paragraph(str(row.get('vehicle_type', '')), table_cell_style),
                    Paragraph(str(row.get('availability', 'Available')), table_cell_style),
                    Paragraph(f"{row.get('rating', 5.0):.1f}/5", table_cell_style),
                    Paragraph(f"{row.get('delivery_success_rate', 1.0)*100:.0f}%", table_cell_style)
                ])
                
        else: # Predictions / AI performance audits
            headers = ['ID', 'Food Item', 'Freshness Prediction', 'Confidence', 'Shelf Life', 'Fraud Flag']
            col_widths = [35, 135, 120, 80, 85, 65]
            table_data = [[Paragraph(h, table_header_style) for h in headers]]
            
            for row in data_list:
                is_fraud = "SUSPICIOUS" if row.get('fraud_flag', 0) == 1 else "Normal"
                table_data.append([
                    Paragraph(str(row.get('id', '')), table_cell_style),
                    Paragraph(str(row.get('food_name', '')), table_cell_style),
                    Paragraph(str(row.get('freshness_prediction', 'N/A')), table_cell_style),
                    Paragraph(f"{row.get('freshness_confidence', 0.0)*100:.1f}%", table_cell_style),
                    Paragraph(f"{row.get('shelf_life_hours', 0.0):.1f} hrs", table_cell_style),
                    Paragraph(is_fraud, table_cell_style)
                ])

        t = Table(table_data, colWidths=col_widths)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E5BFF')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F9FAFB')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ]))
        story.append(t)
        
    doc.build(story)
    return pdf_path
