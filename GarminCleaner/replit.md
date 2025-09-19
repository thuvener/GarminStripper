# Garmin .img File Processor

## Overview

This is a Flask-based web application designed to process Garmin .img map files by removing Arabic characters from their content. The application provides a simple web interface for users to upload .img files, processes them to clean out Arabic text using Unicode pattern matching, and provides the cleaned files for download. This tool is specifically useful for users who need to sanitize Garmin map files that contain unwanted Arabic text content.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Template Engine**: Uses Flask's built-in Jinja2 templating system
- **UI Design**: Simple HTML-based interface with embedded CSS styling
- **User Experience**: Single-page application with file upload form and download functionality
- **Styling Approach**: Inline CSS with responsive design principles for a clean, centered layout

### Backend Architecture
- **Web Framework**: Flask (Python) providing lightweight HTTP server capabilities
- **File Processing**: Custom binary data processing with UTF-8 text extraction and cleaning
- **Session Management**: Flask's built-in session handling with configurable secret keys
- **Error Handling**: Flash messaging system for user feedback

### File Processing Pipeline
- **Upload Validation**: File extension checking (only .img files allowed)
- **Security**: Uses Werkzeug's secure_filename for safe file handling
- **Text Cleaning**: Custom algorithm that preserves binary structure while removing Arabic Unicode characters
- **Character Encoding**: Handles UTF-8 to Latin-1 conversion with error tolerance
- **File Size Limits**: 100MB maximum upload size restriction

### Storage Architecture
- **Upload Directory**: Temporary storage for incoming files
- **Download Directory**: Processed files ready for user download
- **File Organization**: UUID-based naming to prevent conflicts and ensure uniqueness

### Data Processing Logic
- **Arabic Character Detection**: Uses comprehensive Unicode ranges for Arabic script identification
- **Binary Preservation**: Maintains original file structure while cleaning text content
- **Encoding Fallback**: Graceful handling of mixed encoding scenarios with byte-level processing

## External Dependencies

### Python Packages
- **Flask**: Web framework for HTTP handling and routing
- **Werkzeug**: WSGI utilities for secure file uploads and utilities
- **os**: File system operations and environment variable access
- **re**: Regular expression processing for Arabic character pattern matching
- **uuid**: Unique identifier generation for file naming

### System Dependencies
- **File System**: Requires read/write access for upload and download directories
- **Environment Variables**: Uses SESSION_SECRET for Flask session management
- **Unicode Support**: Relies on Python's built-in Unicode handling for text processing

### Configuration Requirements
- **Directory Structure**: Automatic creation of uploads and downloads folders
- **File Permissions**: Write access needed for file processing operations
- **Memory Requirements**: Sufficient RAM for processing files up to 100MB in size