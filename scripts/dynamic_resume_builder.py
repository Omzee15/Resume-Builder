#!/usr/bin/env python3
"""
Dynamic Resume Builder
An interactive script that collects user information and generates a professional resume PDF.
"""

import os
import re
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox, filedialog, ttk, simpledialog
from dataclasses import dataclass, field
from typing import List, Dict, Any
import json
from datetime import datetime
import glob

@dataclass
class PersonalInfo:
    full_name: str = ""
    department_branch: str = ""
    specialization: str = ""
    phone: str = ""
    email: str = ""
    linkedin_handle: str = ""
    linkedin_url: str = ""
    github_handle: str = ""
    github_url: str = ""

@dataclass
class Education:
    degree: str = ""
    institution: str = ""
    location: str = ""
    graduation_date: str = ""

@dataclass
class Project:
    title: str = ""
    technologies: str = ""
    description: str = ""
    achievements: List[str] = field(default_factory=list)
    link: str = ""

@dataclass
class Experience:
    title: str = ""
    company: str = ""
    location: str = ""
    duration: str = ""
    description: str = ""
    achievements: List[str] = field(default_factory=list)

@dataclass
class ResumeData:
    personal_info: PersonalInfo = field(default_factory=PersonalInfo)
    education: List[Education] = field(default_factory=list)
    areas_of_interest: List[str] = field(default_factory=list)
    relevant_courses: List[str] = field(default_factory=list)
    projects: List[Project] = field(default_factory=list)
    programming_languages: List[str] = field(default_factory=list)
    tools_technologies: List[str] = field(default_factory=list)
    frameworks: List[str] = field(default_factory=list)
    databases: List[str] = field(default_factory=list)
    experience: List[Experience] = field(default_factory=list)
    certifications_achievements: List[str] = field(default_factory=list)

class ResumeBuilder:
    def __init__(self):
        self.resume_data = ResumeData()
        self.root = None
        self.saved_resumes_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "saved_resumes")
        # Ensure saved_resumes directory exists
        os.makedirs(self.saved_resumes_dir, exist_ok=True)
        
    def sanitize_latex(self, text: str) -> str:
        """Sanitize text for LaTeX by escaping special characters."""
        # Dictionary of LaTeX special characters and their escaped versions
        latex_special_chars = {
            '\\': r'\textbackslash{}',  # Must be first
            '&': r'\&',
            '$': r'\$',
            '#': r'\#',
            '^': r'\textasciicircum{}',
            '_': r'\_',
            '{': r'\{',
            '}': r'\}',
            '~': r'\textasciitilde{}',
        }
        
        # Replace special characters in order
        for char, escape in latex_special_chars.items():
            text = text.replace(char, escape)
        
        # Handle % specially - only escape if not preceded by backslash
        text = re.sub(r'(?<!\\)%', r'\%', text)
        
        return text
    
    def create_gui(self):
        """Create the main GUI for data collection."""
        self.root = tk.Tk()
        self.root.title("Dynamic Resume Builder")
        self.root.geometry("800x600")
        
        # Create notebook for tabs
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Personal Info Tab
        personal_frame = ttk.Frame(notebook)
        notebook.add(personal_frame, text="Personal Info")
        self.create_personal_info_tab(personal_frame)
        
        # Education Tab
        education_frame = ttk.Frame(notebook)
        notebook.add(education_frame, text="Education")
        self.create_education_tab(education_frame)
        
        # Skills Tab
        skills_frame = ttk.Frame(notebook)
        notebook.add(skills_frame, text="Skills & Interests")
        self.create_skills_tab(skills_frame)
        
        # Projects Tab
        projects_frame = ttk.Frame(notebook)
        notebook.add(projects_frame, text="Projects")
        self.create_projects_tab(projects_frame)
        
        # Experience Tab
        experience_frame = ttk.Frame(notebook)
        notebook.add(experience_frame, text="Experience")
        self.create_experience_tab(experience_frame)
        
        # Certifications Tab
        certifications_frame = ttk.Frame(notebook)
        notebook.add(certifications_frame, text="Certifications")
        self.create_certifications_tab(certifications_frame)
        
        # Buttons Frame
        buttons_frame = ttk.Frame(self.root)
        buttons_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(buttons_frame, text="Save Data", command=self.save_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Load Data", command=self.load_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons_frame, text="Generate PDF", command=self.generate_pdf).pack(side=tk.RIGHT, padx=5)
        ttk.Button(buttons_frame, text="Preview LaTeX", command=self.preview_latex).pack(side=tk.RIGHT, padx=5)
        
    def create_personal_info_tab(self, parent):
        """Create personal information input fields."""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Load saved resume dropdown
        load_frame = ttk.LabelFrame(frame, text="Load Saved Resume", padding=10)
        load_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(load_frame, text="Select a saved resume:").pack(anchor=tk.W)
        
        # Dropdown for saved resumes
        self.saved_resume_var = tk.StringVar()
        self.saved_resume_dropdown = ttk.Combobox(load_frame, textvariable=self.saved_resume_var, 
                                                  state="readonly", width=60)
        self.saved_resume_dropdown.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(load_frame, text="Load", command=self.load_selected_resume).pack(side=tk.LEFT, padx=5)
        ttk.Button(load_frame, text="Refresh", command=self.refresh_saved_resumes).pack(side=tk.LEFT, padx=5)
        
        # Personal info frame
        info_frame = ttk.LabelFrame(frame, text="Personal Information", padding=10)
        info_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create variables
        self.personal_vars = {}
        fields = [
            ("Full Name", "full_name"),
            ("Department/Branch", "department_branch"),
            ("Specialization", "specialization"),
            ("Phone", "phone"),
            ("Email", "email"),
            ("LinkedIn Handle", "linkedin_handle"),
            ("LinkedIn URL", "linkedin_url"),
            ("GitHub Handle", "github_handle"),
            ("GitHub URL", "github_url")
        ]
        
        for i, (label, var_name) in enumerate(fields):
            ttk.Label(info_frame, text=f"{label}:").grid(row=i, column=0, sticky=tk.W, padx=5, pady=5)
            var = tk.StringVar()
            self.personal_vars[var_name] = var
            ttk.Entry(info_frame, textvariable=var, width=50).grid(row=i, column=1, padx=5, pady=5)
        
        # Refresh the dropdown initially
        self.refresh_saved_resumes()
    
    def create_education_tab(self, parent):
        """Create education input fields."""
        self.education_frame = ttk.Frame(parent)
        self.education_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        ttk.Label(self.education_frame, text="Education Entries", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Education list
        self.education_listbox = tk.Listbox(self.education_frame, height=5)
        self.education_listbox.pack(fill=tk.X, pady=5)
        
        # Buttons
        btn_frame = ttk.Frame(self.education_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="Add Education", command=self.add_education).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Edit Selected", command=self.edit_education).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Remove Selected", command=self.remove_education).pack(side=tk.LEFT, padx=5)
    
    def create_skills_tab(self, parent):
        """Create skills and interests input fields."""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Areas of Interest
        ttk.Label(frame, text="Areas of Interest (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(5,0))
        self.areas_of_interest_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.areas_of_interest_var, width=80).pack(fill=tk.X, pady=5)
        
        # Relevant Courses
        ttk.Label(frame, text="Relevant Courses (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10,0))
        self.relevant_courses_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.relevant_courses_var, width=80).pack(fill=tk.X, pady=5)
        
        # Programming Languages
        ttk.Label(frame, text="Programming Languages (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10,0))
        self.programming_languages_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.programming_languages_var, width=80).pack(fill=tk.X, pady=5)
        
        # Tools & Technologies
        ttk.Label(frame, text="Tools & Technologies (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10,0))
        self.tools_technologies_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.tools_technologies_var, width=80).pack(fill=tk.X, pady=5)
        
        # Frameworks
        ttk.Label(frame, text="Frameworks (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10,0))
        self.frameworks_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.frameworks_var, width=80).pack(fill=tk.X, pady=5)
        
        # Databases
        ttk.Label(frame, text="Databases (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10,0))
        self.databases_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.databases_var, width=80).pack(fill=tk.X, pady=5)
    
    def create_projects_tab(self, parent):
        """Create projects input fields."""
        self.projects_frame = ttk.Frame(parent)
        self.projects_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        ttk.Label(self.projects_frame, text="Projects", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Projects list
        self.projects_listbox = tk.Listbox(self.projects_frame, height=8)
        self.projects_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Buttons
        btn_frame = ttk.Frame(self.projects_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="Add Project", command=self.add_project).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Edit Selected", command=self.edit_project).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Remove Selected", command=self.remove_project).pack(side=tk.LEFT, padx=5)
    
    def create_experience_tab(self, parent):
        """Create experience input fields."""
        self.experience_frame = ttk.Frame(parent)
        self.experience_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        ttk.Label(self.experience_frame, text="Work Experience", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Experience list
        self.experience_listbox = tk.Listbox(self.experience_frame, height=8)
        self.experience_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Buttons
        btn_frame = ttk.Frame(self.experience_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(btn_frame, text="Add Experience", command=self.add_experience).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Edit Selected", command=self.edit_experience).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Remove Selected", command=self.remove_experience).pack(side=tk.LEFT, padx=5)
    
    def create_certifications_tab(self, parent):
        """Create certifications and achievements input fields."""
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        ttk.Label(frame, text="Certifications & Achievements", font=("Arial", 12, "bold")).pack(pady=5)
        ttk.Label(frame, text="Enter each certification or achievement on a new line:").pack(anchor=tk.W, pady=5)
        
        self.certifications_text = tk.Text(frame, height=15, width=80)
        self.certifications_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.certifications_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.certifications_text.config(yscrollcommand=scrollbar.set)
    
    def add_education(self):
        """Add a new education entry."""
        self.education_dialog()
    
    def edit_education(self):
        """Edit selected education entry."""
        selection = self.education_listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select an education entry to edit.")
            return
        
        index = selection[0]
        self.education_dialog(index)
    
    def remove_education(self):
        """Remove selected education entry."""
        selection = self.education_listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select an education entry to remove.")
            return
        
        index = selection[0]
        del self.resume_data.education[index]
        self.update_education_listbox()
    
    def education_dialog(self, edit_index=None):
        """Show dialog for adding/editing education."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Education" if edit_index is None else "Edit Education")
        dialog.geometry("500x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Create variables
        degree_var = tk.StringVar()
        institution_var = tk.StringVar()
        location_var = tk.StringVar()
        graduation_date_var = tk.StringVar()
        
        # If editing, populate with existing data
        if edit_index is not None:
            edu = self.resume_data.education[edit_index]
            degree_var.set(edu.degree)
            institution_var.set(edu.institution)
            location_var.set(edu.location)
            graduation_date_var.set(edu.graduation_date)
        
        # Create form
        ttk.Label(dialog, text="Degree/Program:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=degree_var, width=40).grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Institution:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=institution_var, width=40).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Location:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=location_var, width=40).grid(row=2, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Graduation Date:").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=graduation_date_var, width=40).grid(row=3, column=1, padx=5, pady=5)
        
        def save_education():
            education = Education(
                degree=degree_var.get().strip(),
                institution=institution_var.get().strip(),
                location=location_var.get().strip(),
                graduation_date=graduation_date_var.get().strip()
            )
            
            if not education.degree or not education.institution:
                messagebox.showerror("Invalid Input", "Degree and Institution are required.")
                return
            
            if edit_index is not None:
                self.resume_data.education[edit_index] = education
            else:
                self.resume_data.education.append(education)
            
            self.update_education_listbox()
            dialog.destroy()
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Save", command=save_education).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
    
    def update_education_listbox(self):
        """Update the education listbox with current data."""
        self.education_listbox.delete(0, tk.END)
        for edu in self.resume_data.education:
            display_text = f"{edu.degree} - {edu.institution}"
            if edu.graduation_date:
                display_text += f" ({edu.graduation_date})"
            self.education_listbox.insert(tk.END, display_text)
    
    def add_project(self):
        """Add a new project entry."""
        self.project_dialog()
    
    def edit_project(self):
        """Edit selected project entry."""
        selection = self.projects_listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a project to edit.")
            return
        
        index = selection[0]
        self.project_dialog(index)
    
    def remove_project(self):
        """Remove selected project entry."""
        selection = self.projects_listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a project to remove.")
            return
        
        index = selection[0]
        del self.resume_data.projects[index]
        self.update_projects_listbox()
    
    def project_dialog(self, edit_index=None):
        """Show dialog for adding/editing projects."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Project" if edit_index is None else "Edit Project")
        dialog.geometry("600x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Create variables
        title_var = tk.StringVar()
        technologies_var = tk.StringVar()
        description_var = tk.StringVar()
        link_var = tk.StringVar()
        
        # If editing, populate with existing data
        if edit_index is not None:
            project = self.resume_data.projects[edit_index]
            title_var.set(project.title)
            technologies_var.set(project.technologies)
            description_var.set(project.description)
            link_var.set(project.link)
        
        # Create form
        ttk.Label(dialog, text="Project Title:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=title_var, width=50).grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Technologies:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=technologies_var, width=50).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Description:").grid(row=2, column=0, sticky=tk.NW, padx=5, pady=5)
        description_text = tk.Text(dialog, height=3, width=50)
        description_text.grid(row=2, column=1, padx=5, pady=5)
        if edit_index is not None:
            description_text.insert(tk.END, self.resume_data.projects[edit_index].description)
        
        ttk.Label(dialog, text="Project Link (optional):").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=link_var, width=50).grid(row=3, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Achievements (one per line):").grid(row=4, column=0, sticky=tk.NW, padx=5, pady=5)
        achievements_text = tk.Text(dialog, height=8, width=50)
        achievements_text.grid(row=4, column=1, padx=5, pady=5)
        if edit_index is not None:
            achievements_text.insert(tk.END, '\n'.join(self.resume_data.projects[edit_index].achievements))
        
        def save_project():
            achievements = [line.strip() for line in achievements_text.get("1.0", tk.END).strip().split('\n') if line.strip()]
            
            project = Project(
                title=title_var.get().strip(),
                technologies=technologies_var.get().strip(),
                description=description_text.get("1.0", tk.END).strip(),
                achievements=achievements,
                link=link_var.get().strip()
            )
            
            if not project.title:
                messagebox.showerror("Invalid Input", "Project title is required.")
                return
            
            if edit_index is not None:
                self.resume_data.projects[edit_index] = project
            else:
                self.resume_data.projects.append(project)
            
            self.update_projects_listbox()
            dialog.destroy()
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Save", command=save_project).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
    
    def update_projects_listbox(self):
        """Update the projects listbox with current data."""
        self.projects_listbox.delete(0, tk.END)
        for project in self.resume_data.projects:
            display_text = f"{project.title}"
            if project.technologies:
                display_text += f" ({project.technologies})"
            self.projects_listbox.insert(tk.END, display_text)
    
    def add_experience(self):
        """Add a new experience entry."""
        self.experience_dialog()
    
    def edit_experience(self):
        """Edit selected experience entry."""
        selection = self.experience_listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select an experience to edit.")
            return
        
        index = selection[0]
        self.experience_dialog(index)
    
    def remove_experience(self):
        """Remove selected experience entry."""
        selection = self.experience_listbox.curselection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select an experience to remove.")
            return
        
        index = selection[0]
        del self.resume_data.experience[index]
        self.update_experience_listbox()
    
    def experience_dialog(self, edit_index=None):
        """Show dialog for adding/editing experience."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Experience" if edit_index is None else "Edit Experience")
        dialog.geometry("600x500")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Create variables
        title_var = tk.StringVar()
        company_var = tk.StringVar()
        location_var = tk.StringVar()
        duration_var = tk.StringVar()
        
        # If editing, populate with existing data
        if edit_index is not None:
            exp = self.resume_data.experience[edit_index]
            title_var.set(exp.title)
            company_var.set(exp.company)
            location_var.set(exp.location)
            duration_var.set(exp.duration)
        
        # Create form
        ttk.Label(dialog, text="Job Title:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=title_var, width=50).grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Company:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=company_var, width=50).grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Location:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=location_var, width=50).grid(row=2, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Duration (e.g., Jan 2023 - Present):").grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        ttk.Entry(dialog, textvariable=duration_var, width=50).grid(row=3, column=1, padx=5, pady=5)
        
        ttk.Label(dialog, text="Description:").grid(row=4, column=0, sticky=tk.NW, padx=5, pady=5)
        description_text = tk.Text(dialog, height=3, width=50)
        description_text.grid(row=4, column=1, padx=5, pady=5)
        if edit_index is not None:
            description_text.insert(tk.END, self.resume_data.experience[edit_index].description)
        
        ttk.Label(dialog, text="Key Achievements (one per line):").grid(row=5, column=0, sticky=tk.NW, padx=5, pady=5)
        achievements_text = tk.Text(dialog, height=6, width=50)
        achievements_text.grid(row=5, column=1, padx=5, pady=5)
        if edit_index is not None:
            achievements_text.insert(tk.END, '\n'.join(self.resume_data.experience[edit_index].achievements))
        
        def save_experience():
            achievements = [line.strip() for line in achievements_text.get("1.0", tk.END).strip().split('\n') if line.strip()]
            
            experience = Experience(
                title=title_var.get().strip(),
                company=company_var.get().strip(),
                location=location_var.get().strip(),
                duration=duration_var.get().strip(),
                description=description_text.get("1.0", tk.END).strip(),
                achievements=achievements
            )
            
            if not experience.title or not experience.company:
                messagebox.showerror("Invalid Input", "Job title and company are required.")
                return
            
            if edit_index is not None:
                self.resume_data.experience[edit_index] = experience
            else:
                self.resume_data.experience.append(experience)
            
            self.update_experience_listbox()
            dialog.destroy()
        
        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=6, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Save", command=save_experience).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)
    
    def update_experience_listbox(self):
        """Update the experience listbox with current data."""
        self.experience_listbox.delete(0, tk.END)
        for exp in self.resume_data.experience:
            display_text = f"{exp.title} at {exp.company}"
            if exp.duration:
                display_text += f" ({exp.duration})"
            self.experience_listbox.insert(tk.END, display_text)
    
    def refresh_saved_resumes(self):
        """Refresh the dropdown list of saved resumes."""
        if hasattr(self, 'saved_resume_dropdown'):
            # Find all JSON files in saved_resumes directory
            json_files = glob.glob(os.path.join(self.saved_resumes_dir, "*.json"))
            
            # Create display names (filename without extension and path)
            resume_names = []
            for file_path in sorted(json_files, key=os.path.getmtime, reverse=True):
                filename = os.path.basename(file_path)
                name_without_ext = os.path.splitext(filename)[0]
                
                # Format display name
                if name_without_ext.startswith("autosave_"):
                    # Parse timestamp for autosave files
                    timestamp_str = name_without_ext.replace("autosave_", "")
                    try:
                        timestamp = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                        display_name = f"Auto-save: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
                    except ValueError:
                        display_name = name_without_ext
                else:
                    display_name = name_without_ext
                
                resume_names.append(display_name)
            
            self.saved_resume_dropdown['values'] = resume_names
            if resume_names:
                self.saved_resume_dropdown.set("")  # Clear selection
    
    def load_selected_resume(self):
        """Load the selected resume from dropdown."""
        selected_display_name = self.saved_resume_var.get()
        if not selected_display_name:
            messagebox.showwarning("No Selection", "Please select a resume to load.")
            return
        
        # Find the corresponding file
        json_files = glob.glob(os.path.join(self.saved_resumes_dir, "*.json"))
        selected_file = None
        
        for file_path in json_files:
            filename = os.path.basename(file_path)
            name_without_ext = os.path.splitext(filename)[0]
            
            if name_without_ext.startswith("autosave_"):
                timestamp_str = name_without_ext.replace("autosave_", "")
                try:
                    timestamp = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                    display_name = f"Auto-save: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
                    if display_name == selected_display_name:
                        selected_file = file_path
                        break
                except ValueError:
                    if name_without_ext == selected_display_name:
                        selected_file = file_path
                        break
            else:
                if name_without_ext == selected_display_name:
                    selected_file = file_path
                    break
        
        if selected_file:
            self.load_data_from_file(selected_file)
        else:
            messagebox.showerror("Error", "Selected resume file not found.")
    
    def collect_data_from_gui(self):
        """Collect all data from GUI into resume_data object."""
        # Personal info
        for field, var in self.personal_vars.items():
            setattr(self.resume_data.personal_info, field, var.get().strip())
        
        # Skills and interests
        self.resume_data.areas_of_interest = [item.strip() for item in self.areas_of_interest_var.get().split(',') if item.strip()]
        self.resume_data.relevant_courses = [item.strip() for item in self.relevant_courses_var.get().split(',') if item.strip()]
        self.resume_data.programming_languages = [item.strip() for item in self.programming_languages_var.get().split(',') if item.strip()]
        self.resume_data.tools_technologies = [item.strip() for item in self.tools_technologies_var.get().split(',') if item.strip()]
        self.resume_data.frameworks = [item.strip() for item in self.frameworks_var.get().split(',') if item.strip()]
        self.resume_data.databases = [item.strip() for item in self.databases_var.get().split(',') if item.strip()]
        
        # Certifications
        cert_text = self.certifications_text.get("1.0", tk.END).strip()
        self.resume_data.certifications_achievements = [line.strip() for line in cert_text.split('\n') if line.strip()]
    
    def generate_latex_content(self):
        """Generate LaTeX content by replacing placeholders in template."""
        # Only collect from GUI if GUI exists
        if hasattr(self, 'personal_vars'):
            self.collect_data_from_gui()
        
        # Read template
        template_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "latex_docs", "dynamic_resume_template_new.tex")
        try:
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except FileNotFoundError:
            if hasattr(self, 'root') and self.root:
                messagebox.showerror("Error", f"Template file not found: {template_path}")
            else:
                print(f"Error: Template file not found: {template_path}")
            return None
        
        # Replace personal info placeholders
        personal_replacements = {
            'FULL_NAME': self.sanitize_latex(self.resume_data.personal_info.full_name),
            'DEPARTMENT_BRANCH': self.sanitize_latex(self.resume_data.personal_info.department_branch),
            'SPECIALIZATION': self.sanitize_latex(self.resume_data.personal_info.specialization),
            'PHONE': self.sanitize_latex(self.resume_data.personal_info.phone),
            'EMAIL': self.sanitize_latex(self.resume_data.personal_info.email),
            'LINKEDIN_HANDLE': self.sanitize_latex(self.resume_data.personal_info.linkedin_handle),
            'LINKEDIN_URL': self.resume_data.personal_info.linkedin_url,  # URLs don't need sanitization
            'GITHUB_HANDLE': self.sanitize_latex(self.resume_data.personal_info.github_handle),
            'GITHUB_URL': self.resume_data.personal_info.github_url
        }
        
        for placeholder, value in personal_replacements.items():
            content = content.replace(f'{{{{{placeholder}}}}}', value)
        
        # Generate education section
        education_section = ""
        if self.resume_data.education:
            education_latex = ""
            for edu in self.resume_data.education:
                education_latex += f"{self.sanitize_latex(edu.degree)} & {self.sanitize_latex(edu.institution)} & {self.sanitize_latex(edu.location)} \\\\ \n"
            
            education_section = f"""
% EDUCATION TABLE
\\begin{{table}}[h]
\\centering
\\begin{{tabularx}}{{\\textwidth}}{{XXX}}
\\toprule
\\textbf{{Examination}}    & \\textbf{{University}}   & \\textbf{{Institute}} \\\\ 
\\midrule
{education_latex}\\bottomrule \\\\[-0.85cm]
\\end{{tabularx}}
\\end{{table}}
"""
        
        content = content.replace('{{EDUCATION_SECTION}}', education_section)
        
        # Generate areas of interest section
        areas_section = ""
        if self.resume_data.areas_of_interest:
            areas_text = ', '.join([self.sanitize_latex(item) for item in self.resume_data.areas_of_interest])
            areas_section = f"""
% AREAS OF INTEREST
\\noindent
\\resheading{{\\textbf{{AREAS OF INTEREST}}}}\\\\[-0.4cm]
\\begin{{itemize}}
  \\item \\textbf{{{areas_text}}} \\\\[-0.4 cm]
\\end{{itemize}}
"""
        
        content = content.replace('{{AREAS_OF_INTEREST_SECTION}}', areas_section)
        
        # Generate relevant courses section
        courses_section = ""
        if self.resume_data.relevant_courses:
            courses_latex = ""
            courses = [self.sanitize_latex(course) for course in self.resume_data.relevant_courses]
            # Pad to multiple of 3
            while len(courses) % 3 != 0:
                courses.append("")
            
            # Create rows of 3 courses each
            for i in range(0, len(courses), 3):
                row = courses[i:i+3]
                courses_latex += f"      {row[0]} & {row[1]} & {row[2]}\\\\\n"
            
            courses_section = f"""
% RELEVANT COURSES
\\noindent
\\resheading{{\\textbf{{RELEVANT COURSES}}}}\\\\[.2cm]
\\begin{{tabularx}}{{\\textwidth}}{{XXX}}
{courses_latex}\\end{{tabularx}}\\\\
"""
        
        content = content.replace('{{RELEVANT_COURSES_SECTION}}', courses_section)
        
        # Generate projects section
        projects_section = ""
        if self.resume_data.projects:
            projects_latex = ""
            for project in self.resume_data.projects:
                projects_latex += f"\\item \\textbf{{{self.sanitize_latex(project.title)}}}"
                if project.link:
                    projects_latex += f" \\href{{{project.link}}}{{[Link]}}"
                projects_latex += f"\\\\\n"
                
                if project.technologies:
                    projects_latex += f"\\textbf{{Tools \\& Technologies:}} {self.sanitize_latex(project.technologies)}\n"
                
                if project.description or project.achievements:
                    projects_latex += f"\\begin{{itemize}}[noitemsep,nolistsep]\n"
                    
                    if project.description:
                        projects_latex += f"    \\item {self.sanitize_latex(project.description)}\n"
                    
                    for achievement in project.achievements:
                        projects_latex += f"    \\item {self.sanitize_latex(achievement)}\n"
                    
                    projects_latex += f"\\end{{itemize}}\n\n"
            
            projects_section = f"""
% RELEVANT PROJECTS SECTION
\\noindent \\resheading{{\\textbf{{RELEVANT PROJECTS}}}}\\\\[-0.1cm]
\\begin{{itemize}}[noitemsep,nolistsep]
{projects_latex}\\end{{itemize}}
"""
        
        content = content.replace('{{PROJECTS_SECTION}}', projects_section)
        
        # Generate technical skills section
        skills_section = ""
        if (self.resume_data.programming_languages or self.resume_data.tools_technologies or 
            self.resume_data.frameworks or self.resume_data.databases):
            
            skills_items = []
            if self.resume_data.programming_languages:
                prog_langs = ', '.join([self.sanitize_latex(item) for item in self.resume_data.programming_languages])
                skills_items.append(f"    \\item \\textbf{{Programming Languages}}: {prog_langs} \\\\[-0.2cm]")
            
            if self.resume_data.tools_technologies:
                tools = ', '.join([self.sanitize_latex(item) for item in self.resume_data.tools_technologies])
                skills_items.append(f"    \\item \\textbf{{Tools \\& Technologies}}: {tools} \\\\[-0.2cm]")
            
            if self.resume_data.frameworks:
                frameworks = ', '.join([self.sanitize_latex(item) for item in self.resume_data.frameworks])
                skills_items.append(f"    \\item \\textbf{{Frameworks}}: {frameworks} \\\\[-0.2cm]")
            
            if self.resume_data.databases:
                databases = ', '.join([self.sanitize_latex(item) for item in self.resume_data.databases])
                skills_items.append(f"    \\item \\textbf{{Databases}}: {databases} \\\\[-0.2cm]")
            
            skills_latex = '\n'.join(skills_items)
            
            skills_section = f"""
% TECHNICAL SKILLS
\\vspace{{0.2cm}}
\\noindent
\\resheading{{\\textbf{{TECHNICAL SKILLS}}}}\\\\[-0.1cm]
\\begin{{itemize}}[noitemsep,nolistsep]
{skills_latex}
\\end{{itemize}}
"""
        
        content = content.replace('{{TECHNICAL_SKILLS_SECTION}}', skills_section)
        
        # Generate experience section
        experience_section = ""
        if self.resume_data.experience:
            experience_latex = ""
            for exp in self.resume_data.experience:
                experience_latex += f"\\item \\textbf{{{self.sanitize_latex(exp.company)} - {self.sanitize_latex(exp.title)}}}"
                if exp.location:
                    experience_latex += f" | \\textbf{{\\emph{{{self.sanitize_latex(exp.location)}}}}}"
                if exp.duration:
                    experience_latex += f" \\hfill \\emph{{{self.sanitize_latex(exp.duration)}}}"
                experience_latex += f"\\\\[-0.6cm]\n"
                
                if exp.description or exp.achievements:
                    experience_latex += f"\\begin{{itemize}}[noitemsep]\n"
                    
                    if exp.description:
                        experience_latex += f"    \\item {self.sanitize_latex(exp.description)}\n"
                    
                    for achievement in exp.achievements:
                        experience_latex += f"    \\item {self.sanitize_latex(achievement)}\n"
                    
                    experience_latex += f"\\end{{itemize}}\n\n"
            
            experience_section = f"""
% WORK EXPERIENCE & INTERNSHIPS
\\vspace{{0.3cm}}
\\noindent
\\resheading{{\\textbf{{WORK EXPERIENCE \\& INTERNSHIPS}}}}\\\\[-0.1cm]
\\begin{{itemize}}[noitemsep,nolistsep]
{experience_latex}\\end{{itemize}}
"""
        
        content = content.replace('{{EXPERIENCE_SECTION}}', experience_section)
        
        # Generate achievements/certifications section
        achievements_section = ""
        if self.resume_data.certifications_achievements:
            certifications_latex = ""
            for cert in self.resume_data.certifications_achievements:
                # Try to parse if there's a date at the end
                cert_text = self.sanitize_latex(cert)
                if " - " in cert_text:
                    parts = cert_text.split(" - ")
                    title = " - ".join(parts[:-1])
                    date = parts[-1]
                    certifications_latex += f"\\item \\textbf{{{title}}} \\hfill \\emph{{{date}}} \\\\\n"
                else:
                    certifications_latex += f"\\item \\textbf{{{cert_text}}} \\hfill \\emph{{}} \\\\\n"
                certifications_latex += f"Brief description of the achievement or certification.\\\\[-0.2cm]\n\n"
            
            achievements_section = f"""
% ACHIEVEMENTS
\\vspace{{0.4cm}}
\\noindent
\\resheading{{\\textbf{{ACHIEVEMENTS}}}}\\\\[-0.4cm]
\\begin{{itemize}}
\\setlength\\itemsep{{-0.4em}}
{certifications_latex}\\end{{itemize}}
"""
        
        content = content.replace('{{ACHIEVEMENTS_SECTION}}', achievements_section)
        
        return content
    
    def preview_latex(self):
        """Show preview of generated LaTeX content."""
        content = self.generate_latex_content()
        if content:
            preview_window = tk.Toplevel(self.root)
            preview_window.title("LaTeX Preview")
            preview_window.geometry("800x600")
            
            text_widget = tk.Text(preview_window, wrap=tk.NONE)
            text_widget.pack(fill=tk.BOTH, expand=True)
            
            # Add scrollbars
            v_scrollbar = ttk.Scrollbar(preview_window, orient=tk.VERTICAL, command=text_widget.yview)
            v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            text_widget.config(yscrollcommand=v_scrollbar.set)
            
            h_scrollbar = ttk.Scrollbar(preview_window, orient=tk.HORIZONTAL, command=text_widget.xview)
            h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
            text_widget.config(xscrollcommand=h_scrollbar.set)
            
            text_widget.insert(tk.END, content)
            text_widget.config(state=tk.DISABLED)
    
    def generate_pdf(self):
        """Generate PDF from the current data."""
        content = self.generate_latex_content()
        if not content:
            return
        
        # Import the PDF generation functionality
        try:
            import sys
            sys.path.append(os.path.dirname(__file__))
            from tex_to_pdf import compile_latex_to_pdf, show_success_popup
        except ImportError:
            messagebox.showerror("Error", "tex_to_pdf module not found. Please ensure tex_to_pdf.py is in the same directory.")
            return
        
        # Write temporary LaTeX file
        temp_tex_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "latex_docs", "generated_resume.tex")
        try:
            with open(temp_tex_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to write LaTeX file: {str(e)}")
            return
        
        # Generate PDF
        try:
            success, message, pdf_path = compile_latex_to_pdf(temp_tex_path)
            if success and pdf_path and os.path.exists(pdf_path):
                show_success_popup(pdf_path)
            else:
                error_msg = message if message else "PDF generation failed. Please check the LaTeX content."
                messagebox.showerror("Error", error_msg)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate PDF: {str(e)}")
    
    def save_data(self):
        """Save resume data to JSON file with custom name."""
        self.collect_data_from_gui()
        
        # Ask for custom filename
        custom_name = tk.simpledialog.askstring(
            "Save Resume", 
            "Enter a name for this resume:",
            initialvalue=self.resume_data.personal_info.full_name.replace(" ", "_") if self.resume_data.personal_info.full_name else "my_resume"
        )
        
        if custom_name:
            # Sanitize filename
            custom_name = re.sub(r'[^\w\-_\.]', '_', custom_name)
            filename = f"{custom_name}.json"
            filepath = os.path.join(self.saved_resumes_dir, filename)
            
            self.save_data_to_file(filepath, show_message=True)
            self.refresh_saved_resumes()
    
    def save_data_to_file(self, filepath, show_message=True):
        """Save resume data to specified file."""
        try:
            # Convert dataclasses to dictionaries
            data = {
                'saved_at': datetime.now().isoformat(),
                'personal_info': self.resume_data.personal_info.__dict__,
                'education': [edu.__dict__ for edu in self.resume_data.education],
                'areas_of_interest': self.resume_data.areas_of_interest,
                'relevant_courses': self.resume_data.relevant_courses,
                'projects': [proj.__dict__ for proj in self.resume_data.projects],
                'programming_languages': self.resume_data.programming_languages,
                'tools_technologies': self.resume_data.tools_technologies,
                'frameworks': self.resume_data.frameworks,
                'databases': self.resume_data.databases,
                'experience': [exp.__dict__ for exp in self.resume_data.experience],
                'certifications_achievements': self.resume_data.certifications_achievements
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            if show_message:
                messagebox.showinfo("Success", f"Resume data saved successfully!")
                
        except Exception as e:
            error_msg = f"Failed to save data: {str(e)}"
            if show_message:
                messagebox.showerror("Error", error_msg)
            else:
                print(error_msg)
    
    def load_data(self):
        """Load resume data from JSON file using file dialog."""
        filename = filedialog.askopenfilename(
            title="Load Resume Data",
            initialdir=self.saved_resumes_dir,
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            self.load_data_from_file(filename)
    
    def load_data_from_file(self, filename):
        """Load resume data from specified file."""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Load personal info
            personal_info = PersonalInfo(**data.get('personal_info', {}))
            self.resume_data.personal_info = personal_info
            
            # Load education
            self.resume_data.education = [Education(**edu) for edu in data.get('education', [])]
            
            # Load simple lists
            self.resume_data.areas_of_interest = data.get('areas_of_interest', [])
            self.resume_data.relevant_courses = data.get('relevant_courses', [])
            self.resume_data.programming_languages = data.get('programming_languages', [])
            self.resume_data.tools_technologies = data.get('tools_technologies', [])
            self.resume_data.frameworks = data.get('frameworks', [])
            self.resume_data.databases = data.get('databases', [])
            self.resume_data.certifications_achievements = data.get('certifications_achievements', [])
            
            # Load projects
            self.resume_data.projects = [Project(**proj) for proj in data.get('projects', [])]
            
            # Load experience
            self.resume_data.experience = [Experience(**exp) for exp in data.get('experience', [])]
            
            # Update GUI
            self.populate_gui_from_data()
            
            filename_display = os.path.basename(filename)
            messagebox.showinfo("Success", f"Resume data loaded successfully from {filename_display}!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load data: {str(e)}")
    
    def populate_gui_from_data(self):
        """Populate GUI fields with loaded data."""
        # Personal info
        for field, var in self.personal_vars.items():
            value = getattr(self.resume_data.personal_info, field, "")
            var.set(value)
        
        # Skills and interests
        self.areas_of_interest_var.set(', '.join(self.resume_data.areas_of_interest))
        self.relevant_courses_var.set(', '.join(self.resume_data.relevant_courses))
        self.programming_languages_var.set(', '.join(self.resume_data.programming_languages))
        self.tools_technologies_var.set(', '.join(self.resume_data.tools_technologies))
        self.frameworks_var.set(', '.join(self.resume_data.frameworks))
        self.databases_var.set(', '.join(self.resume_data.databases))
        
        # Certifications
        self.certifications_text.delete("1.0", tk.END)
        self.certifications_text.insert(tk.END, '\n'.join(self.resume_data.certifications_achievements))
        
        # Update listboxes
        self.update_education_listbox()
        self.update_projects_listbox()
        self.update_experience_listbox()
    
    def run(self):
        """Run the GUI application."""
        self.create_gui()
        self.root.mainloop()

if __name__ == "__main__":
    builder = ResumeBuilder()
    builder.run()