#!/usr/bin/env python3
"""
Simple LaTeX to PDF Converter
Select a .tex file and generate PDF in Downloads folder
"""

import os
import subprocess
import tempfile
import shutil
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import re
import threading
import time


def check_latex_installation():
    """Check if LaTeX is installed on the system."""
    try:
        result = subprocess.run(['pdflatex', '--version'], 
                              capture_output=True, text=True, timeout=10)
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def find_image_references(tex_content, tex_file_dir):
    """Find all image files referenced in the LaTeX content."""
    # Pattern to match \includegraphics commands
    pattern = r'\\includegraphics(?:\[.*?\])?\{(.*?)\}'
    image_paths = []
    
    for match in re.finditer(pattern, tex_content):
        img_path = match.group(1)
        # Convert relative path to absolute if needed
        if not os.path.isabs(img_path):
            img_path = os.path.join(tex_file_dir, img_path)
        if os.path.exists(img_path):
            image_paths.append(img_path)
    
    return image_paths


def copy_resources(tex_file_path, temp_dir):
    """Copy LaTeX file and its resources to temp directory."""
    tex_file = Path(tex_file_path)
    tex_dir = tex_file.parent
    temp_path = Path(temp_dir)
    
    # Read the LaTeX content
    with open(tex_file, 'r', encoding='utf-8') as f:
        tex_content = f.read()
    
    # Find and copy image files
    image_paths = find_image_references(tex_content, str(tex_dir))
    for img_path in image_paths:
        img_file = Path(img_path)
        # Keep the same relative path in temp directory
        rel_path = os.path.relpath(img_path, str(tex_dir))
        target_path = temp_path / rel_path
        
        # Create necessary subdirectories
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Copy the image file
        shutil.copy2(img_path, target_path)
        
        # Update path in LaTeX content if it was absolute
        if os.path.isabs(img_path):
            tex_content = tex_content.replace(img_path, str(rel_path))
    
    # Write updated LaTeX content
    temp_tex_file = temp_path / tex_file.name
    with open(temp_tex_file, 'w', encoding='utf-8') as f:
        f.write(tex_content)
    
    return temp_tex_file


def compile_latex_to_pdf(tex_file_path):
    """
    Compile LaTeX file to PDF and save to Downloads folder.
    
    Args:
        tex_file_path (str): Path to the .tex file
    
    Returns:
        tuple: (success: bool, message: str, output_path: str or None)
    """
    # Check if LaTeX is installed
    if not check_latex_installation():
        error_msg = ("LaTeX (pdflatex) is not installed or not found in PATH.\n"
                    "Please install MacTeX from: https://www.tug.org/mactex/")
        return False, error_msg, None
    
    # Get the file name without extension
    tex_file = Path(tex_file_path)
    if not tex_file.exists():
        return False, f"File not found: {tex_file_path}", None
    
    if not tex_file.suffix.lower() == '.tex':
        return False, "Please select a .tex file", None
    
    # Set up Downloads folder as output directory
    downloads_path = Path.home() / "Downloads"
    pdf_filename = tex_file.stem + ".pdf"
    final_pdf_path = downloads_path / pdf_filename
    
    # Create temporary directory for LaTeX compilation
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        try:
            # Copy the .tex file and resources to temp directory
            temp_tex_file = copy_resources(tex_file_path, temp_dir)
            
            # Set up environment variables
            env = os.environ.copy()
            env['TEXINPUTS'] = f"{tex_file.parent}:"  # Add original directory to search path
            
            # Run pdflatex twice to resolve references
            for i in range(2):
                result = subprocess.run([
                    'pdflatex', 
                    '-interaction=nonstopmode',
                    '-file-line-error',
                    '-halt-on-error',  # Stop on first error
                    '-output-directory', str(temp_path),
                    str(temp_tex_file)
                ], 
                capture_output=True, 
                text=True, 
                cwd=str(temp_path),
                timeout=120,  # Increased timeout to 2 minutes
                env=env
                )
                
                if result.returncode != 0:
                    # Extract detailed error information
                    error_lines = []
                    log_file = temp_path / f"{tex_file.stem}.log"
                    
                    # First check stdout/stderr for immediate errors
                    if result.stderr:
                        error_lines.append("STDERR Output:")
                        error_lines.extend(result.stderr.split('\n')[:10])
                    
                    if result.stdout:
                        # Look for error patterns in stdout
                        stdout_lines = result.stdout.split('\n')
                        for line in stdout_lines:
                            if any(keyword in line.lower() for keyword in ['error', '!', 'undefined', 'missing', 'emergency stop']):
                                error_lines.append(line.strip())
                    
                    # If no specific errors found in stdout/stderr, check log file
                    if log_file.exists():
                        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                            log_content = f.read()
                            
                            # Look for error messages in the log
                            error_patterns = [
                                r'!(.*?)(?=\n[a-zA-Z]|\nLine|\n\s*\n|$)',  # Errors starting with !
                                r'.*[Ee]rror.*',  # Lines containing "error"
                                r'.*[Uu]ndefined.*',  # Undefined references
                                r'.*[Mm]issing.*',  # Missing items
                            ]
                            
                            for pattern in error_patterns:
                                errors = re.finditer(pattern, log_content, re.MULTILINE | re.DOTALL)
                                for error in errors:
                                    error_text = error.group(0).strip()
                                    if error_text and len(error_text) < 200:  # Avoid very long lines
                                        error_lines.append(error_text)
                    
                    # Format error message
                    if error_lines:
                        # Remove duplicates and limit number of errors shown
                        unique_errors = list(dict.fromkeys(error_lines))[:10]
                        error_msg = "LaTeX compilation failed with the following errors:\n\n"
                        error_msg += "\n".join(unique_errors)
                        
                        # Add helpful suggestions
                        error_msg += "\n\nCommon solutions:"
                        error_msg += "\n• Check for syntax errors in your LaTeX code"
                        error_msg += "\n• Ensure all required packages are available"
                        error_msg += "\n• Verify image file paths are correct"
                        error_msg += "\n• Make sure there are no special characters causing issues"
                    else:
                        error_msg = f"LaTeX compilation failed with return code {result.returncode}"
                        error_msg += f"\n\nStdout: {result.stdout[-500:]}" if result.stdout else ""
                        error_msg += f"\n\nStderr: {result.stderr[-500:]}" if result.stderr else ""
                    
                    return False, error_msg, None
            
            # Check if PDF was generated
            temp_pdf_path = temp_path / pdf_filename
            if temp_pdf_path.exists():
                # Copy PDF to Downloads folder
                shutil.copy2(temp_pdf_path, final_pdf_path)
                success_msg = f"PDF successfully generated!\nSaved to: {final_pdf_path}"
                return True, success_msg, str(final_pdf_path)
            else:
                # Check for auxiliary files that might provide more info
                aux_file = temp_path / f"{tex_file.stem}.aux"
                log_file = temp_path / f"{tex_file.stem}.log"
                if log_file.exists():
                    with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                        log_content = f.read()
                        return False, f"PDF file was not generated. Log file contains:\n{log_content[:500]}...", None
                return False, "PDF file was not generated", None
                
        except subprocess.TimeoutExpired:
            return False, ("LaTeX compilation timed out (2 minutes).\n\n"
                          "This may be caused by:\n"
                          "• Interactive prompts waiting for user input\n"
                          "• Infinite loops in LaTeX code\n"
                          "• Very large documents\n"
                          "• Missing packages causing hangs\n\n"
                          "Try checking your LaTeX file for errors."), None
        except Exception as e:
            return False, f"Unexpected error during compilation:\n{str(e)}", None


def show_success_popup(pdf_path):
    """Show success popup with options to open PDF or show in finder."""
    import subprocess
    
    # Enhanced success popup
    success_window = tk.Tk()
    success_window.title("PDF Generated Successfully!")
    success_window.geometry("450x200")
    success_window.resizable(False, False)
    
    # Center the window
    success_window.update_idletasks()
    x = (success_window.winfo_screenwidth() // 2) - (450 // 2)
    y = (success_window.winfo_screenheight() // 2) - (200 // 2)
    success_window.geometry(f"450x200+{x}+{y}")
    
    # Success message
    tk.Label(success_window, text="🎉 PDF Generated Successfully!", 
            font=("Arial", 14, "bold"), fg="green").pack(pady=20)
    
    tk.Label(success_window, text=f"File saved to:", 
            font=("Arial", 10)).pack(pady=5)
    
    tk.Label(success_window, text=pdf_path, 
            font=("Arial", 9), fg="blue").pack(pady=5)
    
    # Buttons
    button_frame = tk.Frame(success_window)
    button_frame.pack(pady=20)
    
    def open_file():
        subprocess.run(["open", pdf_path])
        success_window.destroy()
    
    def open_folder():
        subprocess.run(["open", "-R", pdf_path])
        success_window.destroy()
    
    tk.Button(button_frame, text="Open PDF", command=open_file, 
             bg="lightgreen", font=("Arial", 10)).pack(side=tk.LEFT, padx=10)
    
    tk.Button(button_frame, text="Show in Finder", command=open_folder, 
             bg="lightblue", font=("Arial", 10)).pack(side=tk.LEFT, padx=10)
    
    tk.Button(button_frame, text="Close", command=success_window.destroy, 
             font=("Arial", 10)).pack(side=tk.LEFT, padx=10)
    
    success_window.mainloop()


def select_tex_file():
    """Show file dialog to select a .tex file."""
    root = tk.Tk()
    root.withdraw()  # Hide the main window
    
    file_path = filedialog.askopenfilename(
        title="Select LaTeX file to convert to PDF",
        filetypes=[
            ("LaTeX files", "*.tex"),
            ("All files", "*.*")
        ],
        initialdir=os.getcwd()
    )
    
    root.destroy()
    return file_path


def main():
    """Main function."""
    print("LaTeX to PDF Converter")
    print("=" * 30)
    
    # Show file selection dialog
    tex_file = select_tex_file()
    
    if not tex_file:
        print("No file selected. Exiting.")
        return
    
    print(f"Selected file: {tex_file}")
    
    # Create progress window
    progress_window = tk.Tk()
    progress_window.title("Converting LaTeX to PDF")
    progress_window.geometry("400x150")
    progress_window.resizable(False, False)
    
    # Center the window
    progress_window.update_idletasks()
    x = (progress_window.winfo_screenwidth() // 2) - (400 // 2)
    y = (progress_window.winfo_screenheight() // 2) - (150 // 2)
    progress_window.geometry(f"400x150+{x}+{y}")
    
    # Add progress bar and status label
    status_label = tk.Label(progress_window, text="Initializing LaTeX compilation...", 
                           font=("Arial", 10))
    status_label.pack(pady=20)
    
    progress_bar = ttk.Progressbar(progress_window, length=350, mode='indeterminate')
    progress_bar.pack(pady=10)
    progress_bar.start()
    
    result_container = {"success": False, "message": "", "output_path": None}
    
    def convert_in_background():
        try:
            # Update status
            status_label.config(text="Checking LaTeX installation...")
            progress_window.update()
            time.sleep(0.5)
            
            # Convert to PDF
            status_label.config(text="Compiling LaTeX document...")
            progress_window.update()
            
            success, message, output_path = compile_latex_to_pdf(tex_file)
            result_container["success"] = success
            result_container["message"] = message
            result_container["output_path"] = output_path
            
        except Exception as e:
            result_container["success"] = False
            result_container["message"] = f"Unexpected error: {str(e)}"
        finally:
            progress_bar.stop()
            progress_window.quit()
    
    # Start conversion in background thread
    conversion_thread = threading.Thread(target=convert_in_background)
    conversion_thread.daemon = True
    conversion_thread.start()
    
    # Wait for conversion to complete
    progress_window.mainloop()
    progress_window.destroy()
    
    # Show results
    if result_container["success"]:
        print(f"✅ Success!")
        print(f"PDF saved to: {result_container['output_path']}")
        show_success_popup(result_container['output_path'])
        
    else:
        print(f"❌ Error: {result_container['message']}")
        # Enhanced error popup
        error_window = tk.Tk()
        error_window.title("LaTeX Compilation Error")
        error_window.geometry("500x300")
        error_window.resizable(True, True)
        
        # Center the window
        error_window.update_idletasks()
        x = (error_window.winfo_screenwidth() // 2) - (500 // 2)
        y = (error_window.winfo_screenheight() // 2) - (300 // 2)
        error_window.geometry(f"500x300+{x}+{y}")
        
        # Error message
        tk.Label(error_window, text="❌ LaTeX Compilation Failed", 
                font=("Arial", 14, "bold"), fg="red").pack(pady=10)
        
        # Scrollable text area for error details
        text_frame = tk.Frame(error_window)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        text_widget = tk.Text(text_frame, wrap=tk.WORD, font=("Courier", 9))
        scrollbar = tk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        
        text_widget.insert(tk.END, result_container['message'])
        text_widget.config(state=tk.DISABLED)
        
        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        tk.Button(error_window, text="Close", command=error_window.destroy, 
                 font=("Arial", 10)).pack(pady=10)
        
        error_window.mainloop()


if __name__ == "__main__":
    main()