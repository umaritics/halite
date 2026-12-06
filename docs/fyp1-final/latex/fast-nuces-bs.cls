%
% FAST-NUCES BS-FYP Final Report Class (FYP Handbook 3rd Ed., Aug 2026)
% Based on official FAST-NUCES BS-FYP Thesis Class v0.3 by Omar Usman Khan
% Updated to enforce exact FAST-NUCES BS FYP Handbook (2026, pp. 17-23) layout:
%   - Paper: Standard A4 (8.27" x 11.69")
%   - Margins: Top=1.5", Bottom=1.0", Left=2.0", Right=1.0"
%   - Body Font: Times New Roman 11 pt, 1.5 line spacing, 6 pt paragraph spacing
%   - Title: 26 pt bold TNR; Subtitle: 20 pt bold TNR
%   - Headings: H1=16 pt Bold Arial, H2=14 pt Bold Arial, H3=13 pt Bold Italic Arial
%   - Headers: Odd pages = Report Title; Even pages = Chapter Title; suppressed on chapter first page
%   - Page numbers: Lowercase Roman (frontmatter), Arabic top-right (body, suppressed on chapter p.1)
%   - Dual-engine compatible: XeLaTeX / Tectonic / LuaLaTeX (system TTF) AND pdfLaTeX (Overleaf)
%

\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{fast-nuces-bs}[2026/12/06 v2.0 FAST-NUCES BS FYP Handbook 2026 Class]

\DeclareOption*{\PassOptionsToClass{\CurrentOption}{book}}
\ProcessOptions\relax
\LoadClass[11pt, a4paper, oneside]{book}

\RequirePackage{iftex}
\RequirePackage{amssymb, amsmath, amsthm, amstext}
\RequirePackage{graphicx}
\RequirePackage{tikz}
\usetikzlibrary{positioning}
\RequirePackage{xcolor}
\RequirePackage{colortbl}
\RequirePackage{booktabs}
\RequirePackage{longtable}
\RequirePackage{tabularx}
\RequirePackage{array}
\RequirePackage{multirow}
\RequirePackage{caption}
\RequirePackage{float}
\RequirePackage{enumitem}
\RequirePackage{listings}
\RequirePackage{fancyhdr}
\RequirePackage{tocloft}
\RequirePackage{titlesec}
\RequirePackage{setspace}
\RequirePackage{etoolbox}
\RequirePackage{ifthen}
\RequirePackage[english]{babel}
\RequirePackage[sort&compress, numbers]{natbib}
\RequirePackage{url}
\RequirePackage{microtype}

% Fonts: Exact Handbook p. 22 (Times New Roman 11pt, Arial headings, Consolas code)
\ifTUTeX
  \RequirePackage{fontspec}
  \setmainfont{Times New Roman}
  \setsansfont{Arial}
  \setmonofont{Consolas}[Scale=0.84]
\else
  \RequirePackage[utf8]{inputenc}
  \RequirePackage[T1]{fontenc}
  \RequirePackage{mathptmx}
  \RequirePackage[scaled=0.95]{helvet}
  \RequirePackage[scaled=0.84]{inconsolata}
\fi

% Margins: Exact FAST-NUCES BS FYP Handbook p. 22
% Top = 1.5", Bottom = 1.0", Left = 2.0", Right = 1.0"
\RequirePackage[
  a4paper,
  top=1.5in,
  bottom=1.0in,
  left=2.0in,
  right=1.0in,
  headheight=24pt,
  headsep=0.30in,
  footskip=0.35in
]{geometry}

% Palette matching Halite visual identity (sober academic navy)
\definecolor{HaliteNavy}{HTML}{1B365D}
\definecolor{HaliteSlate}{HTML}{4A5568}
\definecolor{HaliteRowTint}{HTML}{F4F7FA}
\definecolor{HaliteRule}{HTML}{CBD5E1}
\definecolor{HaliteCodeBg}{HTML}{F8FAFC}

% Hyperref (subtle dark navy links; clean for print and digital reading)
\RequirePackage[
  bookmarks=true,
  bookmarksopen=true,
  bookmarksnumbered=true,
  breaklinks=true,
  linktocpage=true,
  plainpages=false,
  pdfpagelabels=true,
  colorlinks=true,
  linkcolor=HaliteNavy,
  urlcolor=HaliteNavy,
  citecolor=HaliteNavy
]{hyperref}

\ifpdf
  \pdfcompresslevel=9
\fi

% Bibliography title
\renewcommand{\bibname}{References}

% Spacing & Indentation (Handbook p. 22: Line spacing = 1.5, Paragraph spacing = 6pt)
\onehalfspacing
\setlength{\parindent}{0pt}
\setlength{\parskip}{6pt}
\setcounter{secnumdepth}{3}
\setcounter{tocdepth}{2}
\sloppy
\setlength{\emergencystretch}{2.5em}

% Allow URLs and identifiers to break cleanly inside narrow 5.27in text width
\g@addto@macro\UrlBreaks{\do\_\do\-\do\:\do\/\do\.\do\?}

% Compact lists
\setlist[itemize]{itemsep=3pt, topsep=3pt, parsep=2pt, leftmargin=1.4em}
\setlist[enumerate]{itemsep=3pt, topsep=3pt, parsep=2pt, leftmargin=1.6em}

% Indentation for 4+ line quotations (Handbook p. 22: 5 spaces from left)
\renewenvironment{quote}{%
  \list{}{\leftmargin=2.5em\rightmargin=0.5em\topsep=4pt\parsep=2pt}%
  \item\relax\singlespacing\itshape
}{\endlist}

% Caption formatting (Times New Roman 9.5pt italic/bold, single-spaced)
\captionsetup{
  font={small, singlespacing},
  labelfont={bf, color=HaliteNavy},
  textfont={it},
  skip=6pt,
  justification=centering
}
\captionsetup[table]{position=top, skip=5pt}
\captionsetup[figure]{position=bottom, skip=6pt}

% Headings: Exact FAST-NUCES Handbook p. 22
% H1 = 16pt Bold Arial, H2 = 14pt Bold Arial, H3 = 13pt Bold Italic Arial
\titleformat{\chapter}[block]
  {\singlespacing\sffamily\fontsize{16}{20}\selectfont\bfseries\color{HaliteNavy}}
  {\@chapapp\ \thechapter:\ }{0pt}{}
\titleformat{name=\chapter,numberless}[block]
  {\singlespacing\sffamily\fontsize{16}{20}\selectfont\bfseries\color{HaliteNavy}}
  {}{0pt}{}
\titlespacing*{\chapter}{0pt}{0pt}{14pt}

\titleformat{\section}
  {\singlespacing\sffamily\fontsize{14}{18}\selectfont\bfseries\color{HaliteNavy}}
  {\thesection}{0.6em}{}
\titlespacing*{\section}{0pt}{14pt}{6pt}

\titleformat{\subsection}
  {\singlespacing\sffamily\fontsize{13}{17}\selectfont\bfseries\itshape\color{HaliteNavy}}
  {\thesubsection}{0.6em}{}
\titlespacing*{\subsection}{0pt}{10pt}{4pt}

\titleformat{\subsubsection}
  {\singlespacing\sffamily\fontsize{11.5}{15}\selectfont\bfseries\color{HaliteSlate}}
  {\thesubsubsection}{0.5em}{}
\titlespacing*{\subsubsection}{0pt}{8pt}{3pt}

% TOC / LOF / LOT single-spaced & clean
\renewcommand{\cfttoctitlefont}{\sffamily\fontsize{16}{20}\selectfont\bfseries\color{HaliteNavy}}
\renewcommand{\cftloftitlefont}{\sffamily\fontsize{16}{20}\selectfont\bfseries\color{HaliteNavy}}
\renewcommand{\cftlottitlefont}{\sffamily\fontsize{16}{20}\selectfont\bfseries\color{HaliteNavy}}
\setlength{\cftbeforetoctitleskip}{0pt}
\setlength{\cftaftertoctitleskip}{12pt}
\setlength{\cftbeforeloftitleskip}{0pt}
\setlength{\cftafterloftitleskip}{12pt}
\setlength{\cftbeforelottitleskip}{0pt}
\setlength{\cftafterlottitleskip}{12pt}
\setlength{\cftbeforechapskip}{4pt}
\renewcommand{\cftchapfont}{\bfseries\small}
\renewcommand{\cftchappagefont}{\bfseries\small}
\renewcommand{\cftsecfont}{\small}
\renewcommand{\cftsecpagefont}{\small}
\renewcommand{\cftfigfont}{\small}
\renewcommand{\cftfigpagefont}{\small}
\renewcommand{\cfttabfont}{\footnotesize}
\renewcommand{\cfttabpagefont}{\footnotesize}
\setlength{\cftbeforetabskip}{1pt}
\renewcommand{\cftdotsep}{2}

% Metadata macros (backward-compatible with official fast-nuces-bs.cls)
\def\projectid#1{\gdef\@projectid{#1}}
\def\subtitle#1{\gdef\@subtitle{#1}}
\def\runningtitle#1{\gdef\@runningtitle{#1}}
\def\rollnumber#1{\gdef\@rollnumber{#1}}
\def\degreeyear#1{\gdef\@degreeyear{#1}}
\def\degreemonth#1{\gdef\@degreemonth{#1}}
\def\degree#1{\gdef\@degree{#1}}
\def\department#1{\gdef\@department{#1}}
\def\faculty#1{\gdef\@faculty{#1}}
\def\university#1{\gdef\@university{#1}}
\def\crest#1{\gdef\@crest{#1}}
\def\supervisor#1{\gdef\@supervisor{#1}}
\def\cosupervisor#1{\gdef\@cosupervisor{#1}}
\def\sessionduration#1{\gdef\@sessionduration{#1}}
\def\authorone#1#2{\gdef\@authoronename{#1}\gdef\@authoroneroll{#2}}
\def\authortwo#1#2{\gdef\@authortwoname{#1}\gdef\@authortworoll{#2}}
\def\authorthree#1#2{\gdef\@authorthreename{#1}\gdef\@authorthreeroll{#2}}
\def\authorfour#1#2{\gdef\@authorfourname{#1}\gdef\@authorfourroll{#2}}
\def\degreename#1{\gdef\@degreename{#1}}
\def\campuscity#1{\gdef\@campuscity{#1}}
\def\internalexaminer#1{\gdef\@internalexaminer{#1}}
\def\externalexaminer#1#2{\gdef\@externalexaminer{#1\par #2}}
\def\deanname#1{\gdef\@deanname{#1}}
\def\directorname#1{\gdef\@directorname{#1}}
\def\hodname#1{\gdef\@hodname{#1}}
\def\fypcoordinatorname#1{\gdef\@fypcoordinatorname{#1}}
\def\acknowledge#1{\gdef\@acknowledge{#1}}

\def\@runningtitle{Halite: AI-Powered Maintenance Diagnostics and Asset Intelligence Platform}
\def\@subtitle{FYP-I Final Report}
\def\@projectid{F26-131}

% Headers & Page Numbers: Exact FAST-NUCES Handbook p. 22
% - Frontmatter: lowercase Roman numerals at top right
% - Body: Arabic numerals at top right; suppressed on chapter first page (still counted)
% - Odd pages: Report Title; Even pages: Chapter Title; suppressed on chapter first page
\renewcommand{\chaptermark}[1]{\markboth{\@chapapp\ \thechapter:\ #1}{}}
\renewcommand{\sectionmark}[1]{}

\fancypagestyle{frontmatterstyle}{%
  \fancyhf{}
  \fancyhead[R]{\small\thepage}
  \renewcommand{\headrulewidth}{0pt}
  \renewcommand{\footrulewidth}{0pt}
}

\fancypagestyle{bodystyle}{%
  \fancyhf{}
  \fancyhead[L]{\footnotesize\itshape\color{HaliteSlate}\ifthenelse{\isodd{\value{page}}}{\@runningtitle}{\leftmark}}
  \fancyhead[R]{\small\thepage}
  \renewcommand{\headrulewidth}{0.4pt}
  \renewcommand{\headrule}{\hbox to\headwidth{\color{HaliteRule}\leaders\hrule height \headrulewidth\hfill}}
  \renewcommand{\footrulewidth}{0pt}
}

% Chapter first pages: NO header and NO page number (counted per Handbook p. 22)
\fancypagestyle{plain}{%
  \fancyhf{}
  \renewcommand{\headrulewidth}{0pt}
  \renewcommand{\footrulewidth}{0pt}
}

% Frontmatter helper that keeps Roman numbering visible on 1-page frontmatter declarations
\newcommand{\frontchapter}[1]{%
  \clearpage
  \chapter*{#1}%
  \thispagestyle{frontmatterstyle}%
  \addcontentsline{toc}{chapter}{#1}%
  \markboth{#1}{}%
}

% Inline code & table helpers (inherits current size & wraps cleanly at _ / - . , = : { })
\ExplSyntaxOn
\NewDocumentCommand{\code}{m}{%
  \begingroup
    \ttfamily
    \tl_set:Nn \l_tmpa_tl { #1 }
    \tl_replace_all:Nnn \l_tmpa_tl { \_ } { \textunderscore\allowbreak }
    \tl_replace_all:Nnn \l_tmpa_tl { / } { /\allowbreak }
    \tl_replace_all:Nnn \l_tmpa_tl { - } { -\allowbreak }
    \tl_replace_all:Nnn \l_tmpa_tl { . } { .\allowbreak }
    \tl_replace_all:Nnn \l_tmpa_tl { , } { ,\allowbreak }
    \tl_replace_all:Nnn \l_tmpa_tl { = } { =\allowbreak }
    \tl_replace_all:Nnn \l_tmpa_tl { : } { :\allowbreak }
    \tl_use:N \l_tmpa_tl
  \endgroup
}
\ExplSyntaxOff
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}
\newcolumntype{R}[1]{>{\raggedleft\arraybackslash}p{#1}}
\newcolumntype{C}[1]{>{\centering\arraybackslash}p{#1}}
\newcommand{\tblhdr}[1]{\textbf{\sffamily\color{white}#1}}

% Code listing style
\lstset{
  basicstyle=\ttfamily\footnotesize\singlespacing,
  backgroundcolor=\color{HaliteCodeBg},
  frame=single,
  rulecolor=\color{HaliteRule},
  breaklines=true,
  breakatwhitespace=false,
  columns=fullflexible,
  keepspaces=true,
  xleftmargin=4pt,
  xrightmargin=4pt,
  aboveskip=6pt,
  belowskip=6pt
}

% Official Title Page (Handbook p. 17-18 + p. 22 Title 26pt bold / Subtitle 20pt bold + FASTLogo)
\renewcommand{\maketitle}{%
  \begin{titlepage}
    \pagenumbering{Alph}
    \thispagestyle{empty}
    \begin{center}
      \singlespacing
      \vspace*{0.08in}
      {\fontsize{11}{14}\selectfont\sffamily\bfseries\color{HaliteSlate} Project ID: \@projectid}\par
      \vspace{0.22in}
      {\fontsize{26}{35}\selectfont\bfseries\color{HaliteNavy}\@title\par}
      \vspace{0.18in}
      {\fontsize{20}{25}\selectfont\bfseries\@subtitle\par}
      \vspace{0.42in}
      {\fontsize{13}{16}\selectfont Project Team}\par
      \vspace{0.10in}
      {\fontsize{14}{19}\selectfont
      \begin{tabular}{lr}
        \ifx\@authoronename\undefined \else \textbf{\@authoronename} & \@authoroneroll \\ \fi
        \ifx\@authortwoname\undefined \else \textbf{\@authortwoname} & \@authortworoll \\ \fi
        \ifx\@authorthreename\undefined \else \textbf{\@authorthreename} & \@authorthreeroll \\ \fi
        \ifx\@authorfourname\undefined \else \textbf{\@authorfourname} & \@authorfourroll \\ \fi
      \end{tabular}}\par
      \vspace{0.18in}
      {\fontsize{13}{16}\selectfont Session \@sessionduration}\par
      \vspace{0.35in}
      {\fontsize{12}{15}\selectfont Supervised by}\par
      \vspace{0.06in}
      {\fontsize{15}{19}\selectfont\textbf{\@supervisor}}\par
      \ifx\@cosupervisor\undefined \else
        \vspace{0.15in}
        {\fontsize{12}{15}\selectfont Co-Supervised by}\par
        \vspace{0.05in}
        {\fontsize{14}{18}\selectfont\@cosupervisor}\par
      \fi
      \vfill
      \includegraphics[width=1.45in]{FASTLogo.jpg}\par
      \vspace{0.25in}
      {\fontsize{14}{18}\selectfont\bfseries\@department}\par
      \vspace{0.08in}
      {\fontsize{13}{17}\selectfont\bfseries National University of Computer and Emerging Sciences\\
      \@campuscity, Pakistan}\par
      \vspace{0.14in}
      {\fontsize{13}{17}\selectfont\bfseries\@degreemonth, \@degreeyear}\par
    \end{center}
  \end{titlepage}
}
