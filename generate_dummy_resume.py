import pdfkit

html = """
<html>
<body>
<h1>Resume</h1>
<p><strong>Name:</strong> Meharjot Singh</p>
<p><strong>Email:</strong> meharjotsingh0@gmail.com</p>
<p><strong>Experience:</strong> Software Engineer with experience in Python, FastAPI, etc.</p>
</body>
</html>
"""

pdfkit.from_string(html, 'backend/app/static_storage/dummy_resume.pdf')
print("Dummy resume generated")
