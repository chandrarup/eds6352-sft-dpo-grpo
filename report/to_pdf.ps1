# Convert the report .docx to PDF with Word, print the page count, and render each page to PNG for a visual check.
$dir = $PSScriptRoot
$docx = Join-Path $dir "Team11_Final_Report.docx"
$pdf = Join-Path $dir "Team11_Final_Report.pdf"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$d = $word.Documents.Open($docx, $false, $true, $false)
"Word page count: " + $d.ComputeStatistics(2)
"Words: " + $d.ComputeStatistics(0)
$d.ExportAsFixedFormat($pdf, 17)
$d.Close($false)
$word.Quit()
$prev = Join-Path $env:TEMP "team11_report_preview"
New-Item -ItemType Directory -Force $prev | Out-Null
& "$dir\..\.venv\Scripts\python.exe" -c "import fitz,sys; d=fitz.open(sys.argv[1]); print('PDF pages', d.page_count); [p.get_pixmap(dpi=80).save(sys.argv[2]+f'/p{i+1}.png') for i,p in enumerate(d)]" $pdf $prev
"previews in $prev"

