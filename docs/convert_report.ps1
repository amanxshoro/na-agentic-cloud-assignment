# Converts docs\TECHNICAL_REPORT.html -> docs\TECHNICAL_REPORT.pdf using Microsoft Word
$ErrorActionPreference = "Stop"
$dir  = "C:\Users\mR_aMaaanY\OneDrive\Documents\Default Project\sna-agentic-cloud-assignment\docs"
$html = Join-Path $dir "TECHNICAL_REPORT.html"
$pdf  = Join-Path $dir "TECHNICAL_REPORT.pdf"

if (Test-Path $pdf) { Remove-Item $pdf -Force }

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($html, $false, $true)   # ConfirmConversions=false, ReadOnly=true

    # page setup: A4, ~18mm margins
    $ps = $doc.PageSetup
    $ps.PaperSize = 7          # wdPaperA4
    $ps.TopMargin = 51; $ps.BottomMargin = 51
    $ps.LeftMargin = 45; $ps.RightMargin = 45

    # hard page breaks so each major section starts fresh
    foreach ($t in @("2. Cloud Architecture", "3. Network Topology", "4. Linux Server Configuration",
                     "5. Agentic AI Application Architecture", "6. Database Integration",
                     "7. Security Configurations", "8. Testing and Deployment Results",
                     "9. Screenshots", "10. Challenges")) {
        $rng = $doc.Content
        $f = $rng.Find
        $f.ClearFormatting()
        $f.Text = $t
        $f.Forward = $true
        $f.Wrap = 0            # wdFindStop
        $f.MatchCase = $true
        if ($f.Execute()) { $rng.ParagraphFormat.PageBreakBefore = -1 }
    }

    # page numbers in footer, but not on the cover page
    try {
        $ps.DifferentFirstPageHeaderFooter = -1
        $fr = $doc.Sections.Item(1).Footers.Item(1).Range   # primary footer (page 2+)
        $fr.Text = ""
        $fr.ParagraphFormat.Alignment = 1                   # centre
        $null = $fr.Fields.Add($fr, 33)                     # wdFieldPage
    } catch { Write-Output "Footer note: $($_.Exception.Message)" }

    $doc.SaveAs2($pdf, 17)                                 # wdFormatPDF
    $pages = $doc.ComputeStatistics(2)                     # wdStatisticPages
    $doc.Close($false)
    Write-Output "PDF written: $pdf"
    Write-Output "Pages: $pages"
} finally {
    $word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
}
Get-Item $pdf | Select-Object Name, Length, LastWriteTime
