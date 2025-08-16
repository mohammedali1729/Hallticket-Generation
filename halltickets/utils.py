from django.template.loader import render_to_string
from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration
import os
import io
import qrcode
from PIL import Image
import base64
from .models import HallTicketTemplate, HallTicketSettings

def generate_hall_ticket_pdf(hall_ticket, user):
    """Generate PDF for hall ticket"""
    try:
        # Get template and settings
        template = HallTicketTemplate.objects.filter(is_default=True).first()
        if not template:
            template = create_default_template()
        
        settings_obj = HallTicketSettings.objects.first()
        if not settings_obj:
            settings_obj = HallTicketSettings.objects.create()
        
        # Get exam subjects
        exam_subjects = hall_ticket.exam.exam_subjects.all().order_by('exam_date', 'start_time')
        
        # Generate QR code
        qr_code_data = generate_qr_code(hall_ticket)
        
        # Prepare context for template
        context = {
            'student': hall_ticket.student,
            'exam': hall_ticket.exam,
            'hall_ticket': hall_ticket,
            'registration': hall_ticket.registration,
            'settings': settings_obj,
            'exam_subjects': exam_subjects,
            'qr_code': qr_code_data,
            'generation_date': timezone.now(),
        }
        
        # Render HTML content
        html_content = template.html_template
        for key, value in context.items():
            html_content = html_content.replace(f'{{{{{key}}}}}', str(value))
        
        # Create complete HTML document
        full_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Hall Ticket - {hall_ticket.student.roll_number}</title>
            <style>
                {template.css_styles}
            </style>
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        
        # Generate PDF
        font_config = FontConfiguration()
        html_doc = HTML(string=full_html)
        pdf_content = html_doc.write_pdf(font_config=font_config)
        
        # Save PDF file
        filename = f"hall_ticket_{hall_ticket.student.roll_number}_{hall_ticket.exam.id}.pdf"
        file_path = f"hall_tickets/{filename}"
        
        # Ensure directory exists
        full_path = os.path.join(settings.MEDIA_ROOT, 'hall_tickets')
        os.makedirs(full_path, exist_ok=True)
        
        # Write PDF to file
        full_file_path = os.path.join(settings.MEDIA_ROOT, file_path)
        with open(full_file_path, 'wb') as f:
            f.write(pdf_content)
        
        # Update hall ticket record
        hall_ticket.pdf_file.name = file_path
        hall_ticket.template_used = template
        hall_ticket.mark_as_generated(user)
        
        return True
        
    except Exception as e:
        print(f"Error generating hall ticket PDF: {str(e)}")
        return False

def generate_qr_code(hall_ticket):
    """Generate QR code for hall ticket"""
    try:
        # QR code data
        qr_data = f"Student: {hall_ticket.student.roll_number}\n"
        qr_data += f"Exam: {hall_ticket.exam.title}\n"
        qr_data += f"Ticket ID: {hall_ticket.ticket_id}\n"
        qr_data += f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M')}"
        
        # Create QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
        
    except Exception as e:
        print(f"Error generating QR code: {str(e)}")
        return ""

def create_default_template():
    """Create default hall ticket template"""
    html_template = """
    <div class="hall-ticket">
        <div class="header">
            <div class="logo">
                {% if settings.college_logo %}
                    <img src="{{ settings.college_logo.url }}" alt="College Logo" class="college-logo">
                {% endif %}
            </div>
            <div class="college-info">
                <h1>{{ settings.college_name }}</h1>
                <p>{{ settings.college_address }}</p>
                <h2>HALL TICKET</h2>
            </div>
            <div class="student-photo">
                {% if student.photo %}
                    <img src="{{ student.photo.url }}" alt="Student Photo">
                {% endif %}
            </div>
        </div>
        
        <div class="ticket-info">
            <div class="left-section">
                <table class="info-table">
                    <tr>
                        <td><strong>Ticket Number:</strong></td>
                        <td>{{ hall_ticket.ticket_number }}</td>
                    </tr>
                    <tr>
                        <td><strong>Roll Number:</strong></td>
                        <td>{{ student.roll_number }}</td>
                    </tr>
                    <tr>
                        <td><strong>Name:</strong></td>
                        <td>{{ student.get_full_name }}</td>
                    </tr>
                    <tr>
                        <td><strong>Father's Name:</strong></td>
                        <td>{{ student.father_name }}</td>
                    </tr>
                    <tr>
                        <td><strong>Department:</strong></td>
                        <td>{{ student.department.name }}</td>
                    </tr>
                    <tr>
                        <td><strong>Course:</strong></td>
                        <td>{{ student.course.name }}</td>
                    </tr>
                    <tr>
                        <td><strong>Academic Year:</strong></td>
                        <td>{{ student.academic_year.year }}</td>
                    </tr>
                </table>
            </div>
            <div class="right-section">
                {% if qr_code %}
                    <img src="{{ qr_code }}" alt="QR Code" class="qr-code">
                {% endif %}
            </div>
        </div>
        
        <div class="exam-info">
            <h3>{{ exam.title }}</h3>
            <p><strong>Exam Period:</strong> {{ exam.start_date }} to {{ exam.end_date }}</p>
            
            <table class="exam-schedule">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Time</th>
                        <th>Subject</th>
                        <th>Subject Code</th>
                        <th>Room</th>
                    </tr>
                </thead>
                <tbody>
                    {% for exam_subject in exam_subjects %}
                    <tr>
                        <td>{{ exam_subject.exam_date }}</td>
                        <td>{{ exam_subject.start_time }} - {{ exam_subject.end_time }}</td>
                        <td>{{ exam_subject.subject.name }}</td>
                        <td>{{ exam_subject.subject.code }}</td>
                        <td>{{ exam_subject.room_number }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        
        <div class="instructions">
            <h4>INSTRUCTIONS:</h4>
            <ul>
                <li>Bring this hall ticket to the examination hall</li>
                <li>Carry a valid photo ID proof</li>
                <li>Report to the examination center 30 minutes before the exam</li>
                <li>Mobile phones and electronic devices are not allowed</li>
                <li>Use only blue/black ballpoint pen</li>
            </ul>
            {{ exam.instructions|default:"" }}
        </div>
        
        <div class="footer">
            <p>Generated on: {{ generation_date|date:"d/m/Y H:i" }}</p>
            <div class="signatures">
                <div class="signature">
                    <p>Controller of Examinations</p>
                </div>
                <div class="signature">
                    <p>Student Signature</p>
                </div>
            </div>
        </div>
    </div>
    """
    
    css_styles = """
    @page {
        size: A4;
        margin: 1cm;
    }
    
    body {
        font-family: Arial, sans-serif;
        font-size: 12px;
        line-height: 1.4;
        margin: 0;
        padding: 0;
    }
    
    .hall-ticket {
        border: 2px solid #000;
        padding: 20px;
        max-width: 100%;
    }
    
    .header {
        display: flex;
        align-items: center;
        border-bottom: 2px solid #000;
        padding-bottom: 15px;
        margin-bottom: 20px;
    }
    
    .college-logo {
        max-width: 80px;
        max-height: 80px;
    }
    
    .college-info {
        flex: 1;
        text-align: center;
        margin: 0 20px;
    }
    
    .college-info h1 {
        font-size: 24px;
        margin: 0 0 5px 0;
        color: #333;
    }
    
    .college-info h2 {
        font-size: 18px;
        margin: 10px 0 0 0;
        color: #666;
    }
    
    .student-photo img {
        width: 100px;
        height: 120px;
        border: 1px solid #000;
        object-fit: cover;
    }
    
    .ticket-info {
        display: flex;
        margin-bottom: 20px;
    }
    
    .left-section {
        flex: 2;
    }
    
    .right-section {
        flex: 1;
        text-align: center;
    }
    
    .info-table {
        width: 100%;
        border-collapse: collapse;
    }
    
    .info-table td {
        padding: 5px 10px 5px 0;
        vertical-align: top;
    }
    
    .info-table td:first-child {
        width: 150px;
    }
    
    .qr-code {
        max-width: 150px;
        max-height: 150px;
    }
    
    .exam-info {
        margin-bottom: 20px;
    }
    
    .exam-info h3 {
        text-align: center;
        color: #333;
        margin-bottom: 10px;
    }
    
    .exam-schedule {
        width: 100%;
        border-collapse: collapse;
        margin-top: 10px;
    }
    
    .exam-schedule th,
    .exam-schedule td {
        border: 1px solid #000;
        padding: 8px;
        text-align: left;
    }
    
    .exam-schedule th {
        background-color: #f5f5f5;
        font-weight: bold;
    }
    
    .instructions {
        margin-bottom: 20px;
    }
    
    .instructions h4 {
        margin-bottom: 10px;
        color: #333;
    }
    
    .instructions ul {
        margin: 0;
        padding-left: 20px;
    }
    
    .instructions li {
        margin-bottom: 5px;
    }
    
    .footer {
        border-top: 1px solid #000;
        padding-top: 15px;
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
    }
    
    .signatures {
        display: flex;
        gap: 100px;
    }
    
    .signature {
        text-align: center;
        border-top: 1px solid #000;
        padding-top: 5px;
        min-width: 150px;
    }
    
    .signature p {
        margin: 0;
        font-size: 11px;
    }
    """
    
    template = HallTicketTemplate.objects.create(
        name="Default Template",
        html_template=html_template,
        css_styles=css_styles,
        is_default=True
    )
    
    return template

def send_hall_ticket_email(hall_ticket, user):
    """Send hall ticket via email"""
    try:
        settings_obj = HallTicketSettings.objects.first()
        if not settings_obj or not settings_obj.enable_email_notifications:
            return False
        
        if not hall_ticket.pdf_file:
            return False
        
        # Prepare email content
        subject = settings_obj.email_subject_template.format(
            exam_title=hall_ticket.exam.title,
            student_name=hall_ticket.student.get_full_name()
        )
        
        body = settings_obj.email_body_template.format(
            student_name=hall_ticket.student.get_full_name(),
            exam_title=hall_ticket.exam.title,
            roll_number=hall_ticket.student.roll_number
        )
        
        # Create email
        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.EMAIL_HOST_USER,
            to=[hall_ticket.student.email]
        )
        
        # Attach PDF
        email.attach_file(hall_ticket.pdf_file.path)
        
        # Send email
        email.send()
        
        # Update hall ticket status
        hall_ticket.status = 'sent'
        hall_ticket.save()
        
        # Log email sent
        from .models import HallTicketHistory
        HallTicketHistory.objects.create(
            hall_ticket=hall_ticket,
            action='sent',
            user=user,
            notes='Hall ticket sent via email'
        )
        
        return True
        
    except Exception as e:
        print(f"Error sending hall ticket email: {str(e)}")
        return False

