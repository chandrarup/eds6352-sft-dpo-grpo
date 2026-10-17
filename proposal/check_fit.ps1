# Report page count and where the last line sits on the page (Word layout), without exporting.
$docx = Join-Path $PSScriptRoot "EDS_6352_Project_Proposal_Revised.docx"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$d = $word.Documents.Open($docx, $false, $true, $false)
$last = $d.Paragraphs.Last.Range
"pages=" + $d.ComputeStatistics(2) + " words=" + $d.ComputeStatistics(0)
"last line top (pt from page top)=" + $last.Information(6) + " on page " + $last.Information(3)
"page height pt=" + $d.PageSetup.PageHeight + " bottom margin pt=" + $d.PageSetup.BottomMargin
$d.Close($false)
$word.Quit()
