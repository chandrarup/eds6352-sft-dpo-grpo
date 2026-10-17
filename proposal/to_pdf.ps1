# Convert the proposal .docx to PDF with Word, print the page count, and render page 1 to PNG.
$dir = $PSScriptRoot
$docx = Join-Path $dir "EDS_6352_Project_Proposal_Revised.docx"
$pdf = Join-Path $dir "EDS_6352_Project_Proposal_Revised.pdf"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$d = $word.Documents.Open($docx, $false, $false, $false)
"Word page count: " + $d.ComputeStatistics(2)
"Words: " + $d.ComputeStatistics(0)
$d.SaveAs2($pdf, 17)
"saved pdf"
$d.Close($false)
$word.Quit()
& "$dir\..\.venv\Scripts\python.exe" -c "import fitz,sys; d=fitz.open(sys.argv[1]); print('PDF pages', d.page_count); [p.get_pixmap(dpi=110).save(sys.argv[2]+f'_p{i+1}.png') for i,p in enumerate(d)]" $pdf (Join-Path $dir "preview")
