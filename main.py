import os
import glob
import tkinter as tk
import ttkbootstrap as ttk
from tkinter import filedialog, messagebox
from datetime import datetime
import re
import traceback
import sys
import html
import io
import tokenize
from collections import defaultdict
import ast
from string import Template
import yaml
import argparse
from xhtml2pdf import pisa


class PythonScriptsToHTML:

    def __init__(self):
        try:
            # Load config
            with open('config.yaml', 'r') as f:
                self.config = yaml.safe_load(f)
            self.keywords = self.config['keywords']
            self.builtins = self.config['builtins']
            self.keyword_default_color = self.config.get('keyword_default_color', '#0000ff')
            self.keyword_special = self.config.get('keyword_special', {})

            # 1. create the SINGLE root window
            self.root = ttk.Window(themename="solar")
            self.root.withdraw()  # Hide the window (no flash or visibility)
            self.root.title("Python Scripts to HTML Converter")
            self.root.geometry("700x500")

            # 2. create debug_info BEFORE ui needs it
            self.debug_info = tk.StringVar(value="Application started successfully")

            self.center_window()
            self.setup_ui()  # now safe to use debug_info
        except Exception as e:
            print(f"Initialization error: {e}")
            raise

    def center_window(self):
        """Center the window on the screen"""
        self.root.update_idletasks()
        width = 700
        height = 700
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def setup_ui(self):
        """Setup the user interface"""
        try:
            # Create main container with colorful background
            main_container = ttk.Frame(self.root)
            main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

            # Header with colorful background
            header_frame = ttk.Frame(main_container, bootstyle="info")
            header_frame.pack(fill=tk.X, pady=(0, 20))

            # Title
            title_label = ttk.Label(
                header_frame,
                text="🐍 Python Scripts to HTML Converter",
                font=("Helvetica", 18, "bold"),
                bootstyle="inverse-info"
            )
            title_label.pack(pady=15)

            # Description
            desc_label = ttk.Label(
                main_container,
                text="Convert all Python scripts in a folder to a print-ready HTML document\nwith syntax highlighting and proper pagination.",
                justify=tk.CENTER,
                font=("Helvetica", 10)
            )
            desc_label.pack(pady=10)

            # Folder selection frame
            folder_frame = ttk.Labelframe(main_container, text="📁 Folder Selection", bootstyle="success")
            folder_frame.pack(fill=tk.X, pady=10)

            self.folder_var = tk.StringVar()
            folder_entry = ttk.Entry(folder_frame, textvariable=self.folder_var, font=("Helvetica", 10))
            folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 10), pady=10)

            browse_btn = ttk.Button(
                folder_frame,
                text="📂 Browse",
                command=self.browse_folder,
                bootstyle="success-outline",
                width=12
            )
            browse_btn.pack(side=tk.RIGHT, padx=(0, 10), pady=10)

            # Options frame
            options_frame = ttk.Labelframe(main_container, text="⚙️ Conversion Options", bootstyle="warning")
            options_frame.pack(fill=tk.X, pady=10)

            # Create two columns for options
            options_left = ttk.Frame(options_frame)
            options_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)

            options_right = ttk.Frame(options_frame)
            options_right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

            self.include_toc = tk.BooleanVar(value=True)
            toc_check = ttk.Checkbutton(
                options_left,
                text="📑 Include Table of Contents",
                variable=self.include_toc,
                bootstyle="warning-toolbutton"
            )
            toc_check.pack(anchor=tk.W, pady=5)

            self.force_odd_pages = tk.BooleanVar(value=True)
            page_check = ttk.Checkbutton(
                options_left,
                text="📄 Start scripts on odd pages",
                variable=self.force_odd_pages,
                bootstyle="warning-toolbutton"
            )
            page_check.pack(anchor=tk.W, pady=5)

            self.syntax_highlight = tk.BooleanVar(value=True)
            syntax_check = ttk.Checkbutton(
                options_right,
                text="🎨 Enable syntax highlighting",
                variable=self.syntax_highlight,
                bootstyle="warning-toolbutton"
            )
            syntax_check.pack(anchor=tk.W, pady=5)

            self.extract_elements = tk.BooleanVar(value=True)
            elements_check = ttk.Checkbutton(
                options_right,
                text="🔍 Extract essential elements",
                variable=self.extract_elements,
                bootstyle="warning-toolbutton"
            )
            elements_check.pack(anchor=tk.W, pady=5)

            self.generate_pdf = tk.BooleanVar(value=False)
            pdf_check = ttk.Checkbutton(
                options_right,
                text="📄 Generate PDF",
                variable=self.generate_pdf,
                bootstyle="warning-toolbutton"
            )
            pdf_check.pack(anchor=tk.W, pady=5)

            # Action buttons frame
            action_frame = ttk.Frame(main_container)
            action_frame.pack(fill=tk.X, pady=20)

            # Generate button
            generate_btn = ttk.Button(
                action_frame,
                text="🚀 Generate HTML Document",
                command=self.generate_html,
                bootstyle="success",
                width=25
            )
            generate_btn.pack(side=tk.LEFT, padx=(0, 10))

            # Debug button
            debug_btn = ttk.Button(
                action_frame,
                text="🐛 Show Debug Info",
                command=self.show_debug_info,
                bootstyle="info-outline",
                width=15
            )
            debug_btn.pack(side=tk.LEFT)

            # Progress bar - FIXED: removed height parameter
            self.progress = ttk.Progressbar(
                main_container,
                mode='determinate',
                bootstyle="success-striped"
            )
            self.progress.pack(fill=tk.X, pady=10)

            # Status label
            self.status_label = ttk.Label(
                main_container,
                text="✅ Select a folder to begin",
                font=("Helvetica", 9),
                bootstyle="light"
            )
            self.status_label.pack()

            # Debug info label (hidden by default)
            self.debug_label = ttk.Label(
                main_container,
                textvariable=self.debug_info,
                font=("Helvetica", 8),
                bootstyle="light",
                wraplength=650
            )
            self.debug_label.pack(fill=tk.X, pady=5)

            # Footer
            footer_label = ttk.Label(
                main_container,
                text="✨ Generated HTML is optimized for printing with syntax highlighting",
                font=("Helvetica", 8),
                bootstyle="secondary",
                justify=tk.CENTER
            )
            footer_label.pack(side=tk.BOTTOM, pady=10)

        except Exception as e:
            print(f"UI setup error: {e}")
            raise

    def update_debug_info(self, message):
        """Update debug information"""
        self.debug_info.set(f"🔍 {message}")
        self.root.update()
        print(f"DEBUG: {message}")  # Also print to console

    def show_debug_info(self):
        """Show detailed debug information"""
        try:
            debug_window = ttk.Toplevel(self.root)
            debug_window.title("Debug Information")
            debug_window.geometry("600x400")

            # Center debug window
            debug_window.update_idletasks()
            x = (debug_window.winfo_screenwidth() // 2) - (600 // 2)
            y = (debug_window.winfo_screenheight() // 2) - (400 // 2)
            debug_window.geometry(f'600x400+{x}+{y}')

            # Create a frame with scrollbar
            main_frame = ttk.Frame(debug_window)
            main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            # Add scrollbar
            scrollbar = ttk.Scrollbar(main_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

            text_widget = tk.Text(
                main_frame,
                wrap=tk.WORD,
                font=("Consolas", 9),
                yscrollcommand=scrollbar.set
            )
            text_widget.pack(fill=tk.BOTH, expand=True)

            scrollbar.config(command=text_widget.yview)

            debug_content = f"""
Python Scripts to HTML Converter - Debug Information
===================================================

Current Folder: {self.folder_var.get() or 'Not selected'}
Options:
  - Include TOC: {self.include_toc.get()}
  - Force odd pages: {self.force_odd_pages.get()}
  - Syntax highlight: {self.syntax_highlight.get()}
  - Extract elements: {self.extract_elements.get()}
  - Generate PDF: {self.generate_pdf.get()}

Last Debug Message: {self.debug_info.get()}

Application State: Running
Tkinter Version: {tk.TkVersion}
Python Version: {sys.version}

Files in selected folder:
"""

            # Add file list if folder is selected
            folder_path = self.folder_var.get()
            if folder_path and os.path.exists(folder_path):
                python_files = glob.glob(os.path.join(folder_path, "**/*.py"), recursive=True)
                debug_content += f"Found {len(python_files)} Python files:\n"
                for i, file_path in enumerate(sorted(python_files)):
                    filename = os.path.basename(file_path)
                    file_size = os.path.getsize(file_path)
                    debug_content += f"  {i + 1}. {filename} ({file_size} bytes)\n"
            else:
                debug_content += "No folder selected or folder doesn't exist\n"

            text_widget.insert(tk.END, debug_content)
            text_widget.config(state=tk.DISABLED)

        except Exception as e:
            messagebox.showerror("Debug Error", f"Failed to show debug info: {str(e)}")

    def browse_folder(self):
        """Browse for folder containing Python scripts"""
        try:
            self.update_debug_info("Opening folder browser...")
            folder_path = filedialog.askdirectory(title="Select folder containing Python scripts")
            if folder_path:
                self.folder_var.set(folder_path)
                python_files = glob.glob(os.path.join(folder_path, "**/*.py"), recursive=True)
                status_text = f"✅ Selected: {os.path.basename(folder_path)} ({len(python_files)} Python files including subfolders)"
                self.status_label.config(text=status_text)
                self.update_debug_info(f"Folder selected: {folder_path} with {len(python_files)} Python files")

                # Update progress to show readiness
                self.progress['value'] = 0
            else:
                self.update_debug_info("Folder selection cancelled")
        except Exception as e:
            error_msg = f"Error in browse_folder: {str(e)}"
            self.update_debug_info(error_msg)
            messagebox.showerror("Error", f"Failed to browse folder: {str(e)}")

    def extract_essential_elements(self, content):
        """Extract classes, functions, and important code structures"""
        try:
            elements = []

            # Patterns for different code elements
            patterns = {
                'class': r'^class\s+(\w+)',
                'function': r'^def\s+(\w+)',
                'async_function': r'^async\s+def\s+(\w+)',
                'main_block': r'if\s+__name__\s*==\s*[\'"]__main__[\'"]:'
            }

            lines = content.split('\n')
            for i, line in enumerate(lines):
                line = line.strip()

                # Check for classes
                class_match = re.match(patterns['class'], line)
                if class_match:
                    elements.append({
                        'type': 'class',
                        'name': class_match.group(1),
                        'line_number': i + 1,
                        'line': line
                    })

                # Check for functions
                func_match = re.match(patterns['function'], line)
                if func_match and not line.startswith('async def'):
                    elements.append({
                        'type': 'function',
                        'name': func_match.group(1),
                        'line_number': i + 1,
                        'line': line
                    })

                # Check for async functions
                async_match = re.match(patterns['async_function'], line)
                if async_match:
                    elements.append({
                        'type': 'async_function',
                        'name': async_match.group(1),
                        'line_number': i + 1,
                        'line': line
                    })

                # Check for main block
                if re.search(patterns['main_block'], line):
                    elements.append({
                        'type': 'main_block',
                        'name': 'Main execution block',
                        'line_number': i + 1,
                        'line': line
                    })

            self.update_debug_info(f"Extracted {len(elements)} essential elements from code")
            return elements

        except Exception as e:
            self.update_debug_info(f"Error in extract_essential_elements: {str(e)}")
            return []

    def highlight_syntax(self, code):
        """Enhanced syntax highlighting for Python code using tokenize"""
        if not self.syntax_highlight.get():
            return html.escape(code)

        lines = code.splitlines(keepends=True)
        tokens_by_line = defaultdict(list)
        is_def_name = False
        prev_str = ''

        try:
            for tok in tokenize.generate_tokens(io.StringIO(code).readline):
                if tok.type in (tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER):
                    continue
                tokens_by_line[tok.start[0]].append(tok)

            highlighted = []

            for line_num, line in enumerate(lines, 1):
                if line_num in tokens_by_line:
                    line_tokens = sorted(tokens_by_line[line_num], key=lambda t: t.start[1])
                    line_highlighted = []
                    col = 0
                    for tok in line_tokens:
                        # Append whitespace before token
                        line_highlighted.append(html.escape(line[col:tok.start[1]]))

                        tok_type = tokenize.tok_name[tok.type]
                        tok_str = tok.string
                        span = ''

                        if tok_type == 'STRING':
                            span = 'string'
                        elif tok_type == 'NUMBER':
                            span = 'number'
                        elif tok_type == 'COMMENT':
                            span = 'comment'
                        elif tok_type == 'NAME':
                            if tok_str in self.keywords:
                                span = 'keyword'
                                if tok_str in self.keyword_special:
                                    span += f' keyword-{tok_str.lower()}'
                            elif tok_str in self.builtins:
                                span = 'builtin'
                            else:
                                span = 'variable'

                            # Override for definition names
                            if is_def_name:
                                span = 'definition'
                                is_def_name = False
                        elif tok_type == 'OP':
                            span = 'operator'

                        if span:
                            line_highlighted.append(f'<span class="{span}">{html.escape(tok_str)}</span>')
                        else:
                            line_highlighted.append(html.escape(tok_str))

                        col = tok.end[1]

                        # Update state for definitions
                        if tok_type == 'NAME':
                            if tok_str in ('def', 'class'):
                                is_def_name = True
                            elif prev_str == 'async' and tok_str == 'def':
                                is_def_name = True
                        prev_str = tok_str

                    # Append rest of line
                    line_highlighted.append(html.escape(line[col:]))

                    highlighted.append(''.join(line_highlighted))
                else:
                    highlighted.append(html.escape(line))

            self.update_debug_info("Syntax highlighting applied successfully")
            return ''.join(highlighted)

        except (tokenize.TokenError, IndentationError) as e:
            self.update_debug_info(f"Syntax highlighting failed due to code error: {str(e)}")
            return html.escape(code)

        except Exception as e:
            real = traceback.format_exc()
            self.update_debug_info(f"highlight_syntax crashed:\n{real}")
            raise

    def generate_html(self):
        """Generate the HTML document"""
        try:
            self.update_debug_info("Starting HTML generation process...")

            folder_path = self.folder_var.get()
            if not folder_path:
                messagebox.showerror("Error", "Please select a folder first.")
                self.update_debug_info("Generation failed: No folder selected")
                return

            if not os.path.exists(folder_path):
                messagebox.showerror("Error", "Selected folder does not exist.")
                self.update_debug_info("Generation failed: Folder doesn't exist")
                return

            self.update_debug_info(f"Looking for Python files in: {folder_path}")
            python_files = glob.glob(os.path.join(folder_path, "**/*.py"), recursive=True)

            if not python_files:
                messagebox.showerror("Error", "No Python files found in the selected folder.")
                self.update_debug_info("Generation failed: No Python files found")
                return

            self.update_debug_info(f"Found {len(python_files)} Python files")

            output_path = filedialog.asksaveasfilename(
                title="Save HTML as",
                defaultextension=".html",
                filetypes=[("HTML files", "*.html")],
                initialfile="python_scripts.html"
            )

            if not output_path:
                self.update_debug_info("Generation cancelled: No output path specified")
                self.progress['value'] = 0
                self.status_label.config(text="✅ Select a folder to begin")
                return

            self.update_debug_info(f"Output path: {output_path}")

            self.status_label.config(text="🔄 Generating HTML document...")
            self.progress['value'] = 10
            self.root.update()

            # Build HTML content
            self.update_debug_info("Creating HTML structure...")
            html_content = self.create_html_structure(python_files, folder_path)

            self.progress['value'] = 80
            self.root.update()

            # Save HTML file
            self.update_debug_info(f"Saving HTML file to: {output_path}")
            try:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                self.update_debug_info("File saved successfully")
            except Exception as e:
                self.update_debug_info(f"Error saving file: {str(e)}")
                raise

            self.progress['value'] = 100
            self.status_label.config(text="✅ HTML generated successfully!")
            self.update_debug_info("HTML generation completed successfully")

            # Generate PDF if checked
            if self.generate_pdf.get():
                pdf_path = output_path.replace('.html', '.pdf')
                self.update_debug_info(f"Generating PDF to: {pdf_path}")
                self.status_label.config(text="🔄 Generating PDF...")
                self.root.update()
                with open(pdf_path, "wb") as pdf_file:
                    pisa_status = pisa.CreatePDF(html_content, dest=pdf_file)
                if pisa_status.err:
                    messagebox.showerror("PDF Error", f"PDF generation failed with error: {pisa_status.err}")
                    self.update_debug_info(f"PDF generation failed: {pisa_status.err}")
                else:
                    self.update_debug_info("PDF generated successfully")
                    messagebox.showinfo("PDF Success", f"PDF saved as: {pdf_path}")

            # Show success message with file location
            messagebox.showinfo(
                "Success",
                f"🎉 HTML document generated successfully!\n\n"
                f"📁 Saved as: {output_path}\n"
                f"📊 Total files processed: {len(python_files)}\n\n"
                f"The file is ready for printing with syntax highlighting and proper pagination."
            )

        except Exception as e:
            error_msg = f"❌ Failed to generate HTML: {str(e)}\n\nTraceback:\n{traceback.format_exc()}"
            self.update_debug_info(f"Generation error: {str(e)}")
            messagebox.showerror("Error", error_msg)
            self.status_label.config(text="❌ Error occurred")
            self.progress['value'] = 0

    def create_html_structure(self, python_files, folder_path):
        """Create the complete HTML structure"""
        try:
            self.update_debug_info("Building HTML structure...")

            # Extract essential elements for TOC
            toc_elements = {}
            file_contents = {}

            self.update_debug_info("Reading and processing Python files...")
            for file_path in sorted(python_files):
                filename = os.path.relpath(file_path, folder_path)  # Use relative path for nested files
                try:
                    size = os.path.getsize(file_path)
                    if size == 0:  # skip empty __init__.py etc.
                        self.update_debug_info(f"Skipped empty file: {filename}")
                        continue
                    with open(file_path, 'r', encoding='utf-8-sig') as f:
                        content = f.read()
                    content = content.replace('\t', '    ')  # Replace tabs with 4 spaces for consistent indentation
                    file_contents[filename] = content

                    if self.extract_elements.get():
                        toc_elements[filename] = self.extract_essential_elements(content)
                    else:
                        toc_elements[filename] = []
                except UnicodeDecodeError as e:
                    self.update_debug_info(f"Skipped invalid encoding in {filename}: {str(e)}")
                    continue
                except Exception as e:
                    real = traceback.format_exc()
                    self.update_debug_info(f"Error processing {filename}:\n{real}")
                    continue

            self.update_debug_info("All files processed, generating HTML content...")

            # Build HTML
            html_content = self.generate_html_content(python_files, folder_path, file_contents, toc_elements)

            self.update_debug_info("HTML content generated successfully")
            return html_content

        except Exception as e:
            self.update_debug_info(f"Error in create_html_structure: {str(e)}")
            raise

    def generate_css(self):
        with open('template.css', 'r') as f:
            css = f.read()

        # Append special keyword classes
        special_css = ''
        for kw, color in self.keyword_special.items():
            special_css += f'.keyword-{kw.lower()} {{ color: {color}; }}\n'

        return css + special_css

    def generate_html_content(self, python_files, folder_path, file_contents, toc_elements):
        """Generate the actual HTML content using template"""
        try:
            sorted_files = sorted(file_contents.keys())

            # Header content
            header_content = ''
            page_class = "page toc-page" if self.include_toc.get() else "page"
            header_content += f'<div class="{page_class}">\n'
            header_content += '<h1>Python Scripts Collection</h1>\n'
            header_content += '<div class="file-info">\n'
            header_content += f"<strong>Generated on:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br>\n"
            header_content += f'<strong>Total files:</strong> {len(sorted_files)}<br>\n'
            header_content += f'<strong>Folder:</strong> {os.path.basename(folder_path)}\n'
            header_content += '</div>\n\n'

            # TOC content
            toc_content = ''
            if self.include_toc.get():
                toc_content += "<h2>Table of Contents</h2>\n"
                for i, filename in enumerate(sorted_files, 1):
                    toc_content += f'<div class="toc-item">{i}. <a href="#file{i}">{filename}</a></div>\n'
                    elements = toc_elements.get(filename, [])
                    for element in elements[:10]:
                        type_class = f"{element['type']}-type"
                        toc_content += f'''
<div class="toc-subitem">
    <span class="element-type {type_class}">{element['type']}</span>
    {element['name']} (line {element['line_number']})
</div>
'''
            header_content += toc_content + '</div>\n'  # Close header div if TOC included

            # Files content
            files_content = ''
            for i, filename in enumerate(sorted_files, 1):
                content = file_contents[filename]
                elements = toc_elements.get(filename, [])

                page_class = "page script-start" if self.force_odd_pages.get() else "page"
                files_content += f'<div class="{page_class}">\n'
                files_content += f'<h2 id="file{i}">{filename}</h2>\n'

                file_path = os.path.join(folder_path, filename)
                file_size = os.path.getsize(file_path)
                lines = content.split('\n')
                non_empty_lines = [line for line in lines if line.strip()]

                files_content += f'''
<div class="file-info">
    <strong>File size:</strong> {file_size} bytes<br>
    <strong>Full path:</strong> {file_path}<br>
    <strong>Total lines:</strong> {len(lines)} | 
    <strong>Non-empty lines:</strong> {len(non_empty_lines)}<br>
    <strong>Essential elements:</strong> {len(elements)}
</div>
'''

                if elements and self.extract_elements.get():
                    files_content += '<div class="essential-section">\n'
                    files_content += '<h3>Essential Code Elements</h3>\n'
                    for element in elements:
                        type_class = f"{element['type']}-type"
                        files_content += f'''
<div style="margin: 5px 0;">
    <span class="element-type {type_class}">{element['type']}</span>
    <strong>{element['name']}</strong> (line {element['line_number']})
</div>
'''
                    files_content += '</div>\n'

                files_content += '<h3>Complete Source Code</h3>\n'
                files_content += '<pre><code>'
                try:
                    highlighted_code = self.highlight_syntax(content)
                    files_content += highlighted_code
                except Exception as e:
                    files_content += f"# Error processing file: {str(e)}"
                files_content += '</code></pre>\n'
                files_content += '</div>\n'

            # Load template
            with open('template.html', 'r') as f:
                html_template = Template(f.read())

            # Render template
            return html_template.substitute(css_style=self.generate_css(), header_content=header_content, files_content=files_content)

        except Exception as e:
            real = traceback.format_exc()
            self.update_debug_info(f"generate_html_content crashed:\n{real}")
            raise

    def run(self):
        """Start the application"""
        try:
            self.root.deiconify()  # Show the window when ready
            self.root.mainloop()
        except Exception as e:
            print(f"Application error: {e}")


def run_cli():
    parser = argparse.ArgumentParser(description="Convert Python scripts to HTML report via CLI")
    parser.add_argument('folder_path', type=str, help="Path to the folder containing Python scripts")
    parser.add_argument('--output', type=str, default="python_scripts.html", help="Output HTML file path")
    parser.add_argument('--pdf', action='store_true', help="Generate PDF instead of HTML")
    parser.add_argument('--include-toc', action='store_true', default=True, help="Include Table of Contents")
    parser.add_argument('--force-odd-pages', action='store_true', default=True, help="Start scripts on odd pages")
    parser.add_argument('--syntax-highlight', action='store_true', default=True, help="Enable syntax highlighting")
    parser.add_argument('--extract-elements', action='store_true', default=True, help="Extract essential elements")

    args = parser.parse_args()

    app = PythonScriptsToHTML()
    app.include_toc.set(args.include_toc)
    app.force_odd_pages.set(args.force_odd_pages)
    app.syntax_highlight.set(args.syntax_highlight)
    app.extract_elements.set(args.extract_elements)

    python_files = glob.glob(os.path.join(args.folder_path, "**/*.py"), recursive=True)
    if not python_files:
        print("No Python files found.")
        return

    html_content = app.create_html_structure(python_files, args.folder_path)

    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"HTML saved to {args.output}")

    if args.pdf:
        pdf_path = args.output.replace('.html', '.pdf')
        with open(pdf_path, "wb") as pdf_file:
            pisa_status = pisa.CreatePDF(html_content, dest=pdf_file)
        if pisa_status.err:
            print(f"PDF generation failed: {pisa_status.err}")
        else:
            print(f"PDF saved to {pdf_path}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_cli()
    else:
        try:
            app = PythonScriptsToHTML()
            app.run()
        except Exception as e:
            print(f"Failed to start application: {e}")
            messagebox.showerror("Startup Error", f"Failed to start application: {e}")