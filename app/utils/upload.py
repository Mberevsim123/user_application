import os
import uuid
from typing import Optional, Tuple, Dict, Any, List
from werkzeug.utils import secure_filename
from werkzeug.datastructures import FileStorage
import logging

from app.config import settings


UPLOAD_SUBDIRECTORIES = [
    '',
    'images',
    'images/projects',
    'images/profile',
    'images/logos',
    'images/blog',
    'images/testimonials',
    'images/certifications',
    'documents',
    'temp',
    'thumbnails',
]


def resolve_upload_folder(upload_folder: str = None) -> str:
    """Resolve the configured upload folder to an absolute filesystem path."""
    configured_folder = upload_folder or settings.UPLOAD.UPLOAD_FOLDER
    if os.path.isabs(configured_folder):
        return configured_folder

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    return os.path.join(project_root, configured_folder)


def ensure_upload_directories(upload_folder: str = None) -> str:
    """Create the upload root and known media subdirectories."""
    root = resolve_upload_folder(upload_folder)
    for subdirectory in UPLOAD_SUBDIRECTORIES:
        os.makedirs(os.path.join(root, subdirectory), exist_ok=True)
    return root


def media_url_for_path(file_path: str) -> str:
    """Build the public media URL for a saved upload path."""
    if not file_path:
        return ''

    upload_root = os.path.abspath(resolve_upload_folder())
    absolute_path = os.path.abspath(file_path)
    try:
        relative_path = os.path.relpath(absolute_path, upload_root)
    except ValueError:
        relative_path = os.path.basename(file_path)

    if relative_path.startswith('..'):
        normalized = absolute_path.replace(os.sep, '/').lstrip('/')
        static_marker = 'static/uploads/'
        if static_marker in normalized:
            relative_path = normalized.split(static_marker, 1)[1]
        else:
            relative_path = os.path.basename(file_path)

    media_url = settings.UPLOAD.MEDIA_URL.strip() or '/media'
    return f"/{media_url.strip('/')}/{relative_path.replace(os.sep, '/')}"


class UploadManager:
    """Manage file uploads with security and optimization"""

    def __init__(self):
        self.upload_folder = resolve_upload_folder(settings.UPLOAD.UPLOAD_FOLDER)
        self.allowed_extensions = settings.UPLOAD.ALLOWED_EXTENSIONS
        self.allowed_mime_types = settings.UPLOAD.ALLOWED_MIME_TYPES
        self.max_size = settings.UPLOAD.MAX_CONTENT_LENGTH

        # Create upload directories
        self._create_directories()

    @staticmethod
    def _resolve_upload_folder(upload_folder: str) -> str:
        return resolve_upload_folder(upload_folder)

    def _create_directories(self):
        """Create necessary upload directories"""
        ensure_upload_directories(self.upload_folder)

    def upload_file(self, file: FileStorage, subfolder: str = '',
                    generate_unique_name: bool = True,
                    allowed_extensions: Optional[List[str]] = None,
                    allowed_mime_types: Optional[List[str]] = None) -> Dict[str, Any]:
        """Upload a file with validation"""
        # Validate file
        if not file or not file.filename:
            return {'success': False, 'error': 'No file provided'}

        # Check file size
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(0)

        if size > self.max_size:
            return {'success': False, 'error': f'File size exceeds {self.max_size // (1024 * 1024)}MB'}

        # Validate extension
        filename = secure_filename(file.filename)
        ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        valid_extensions = allowed_extensions or self.allowed_extensions
        valid_mime_types = allowed_mime_types or self.allowed_mime_types

        if ext not in valid_extensions:
            return {'success': False,
                    'error': f'File type .{ext} not allowed. Allowed: {", ".join(valid_extensions)}'}

        # Validate MIME type
        mime_type = file.content_type or ''
        if mime_type and any(mt in mime_type for mt in valid_mime_types):
            # MIME type is valid
            pass
        elif mime_type:
            # Check if mime type is allowed
            if mime_type not in valid_mime_types:
                return {'success': False, 'error': f'MIME type {mime_type} not allowed'}

        # Generate unique filename
        if generate_unique_name:
            unique_id = uuid.uuid4().hex
            new_filename = f"{unique_id}.{ext}"
        else:
            new_filename = filename

        # Create subfolder path
        safe_subfolder = subfolder.strip('/\\')
        subfolder_path = os.path.abspath(os.path.join(self.upload_folder, safe_subfolder))
        upload_root = os.path.abspath(self.upload_folder)
        if subfolder_path != upload_root and not subfolder_path.startswith(upload_root + os.sep):
            return {'success': False, 'error': 'Invalid upload folder'}
        os.makedirs(subfolder_path, exist_ok=True)

        # Full path
        file_path = os.path.join(subfolder_path, new_filename)

        try:
            # Save file
            file.save(file_path)

            return {
                'success': True,
                'filename': new_filename,
                'original_name': filename,
                'path': file_path,
                'url': self.get_file_url(file_path),
                'size': size,
                'ext': ext,
                'mime_type': mime_type
            }

        except Exception as e:
            logging.error(f"File upload failed: {str(e)}")
            return {'success': False, 'error': f'Failed to save file: {str(e)}'}

    def delete_file(self, file_path: str) -> bool:
        """Delete a file"""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
        except Exception as e:
            logging.error(f"File deletion failed: {str(e)}")
        return False

    def get_file_url(self, file_path: str) -> str:
        """Get public URL for a file"""
        return media_url_for_path(file_path)

    def get_file_size(self, file_path: str) -> int:
        """Get file size in bytes"""
        try:
            return os.path.getsize(file_path)
        except:
            return 0


class ImageProcessor:
    """Process images with optimization"""

    @staticmethod
    def optimize_image(image_path: str,
                       max_width: int = None,
                       max_height: int = None,
                       quality: int = None,
                       format: str = 'webp') -> str:
        """Optimize image for web"""
        try:
            from PIL import Image

            if max_width is None:
                max_width = settings.UPLOAD.IMAGE_MAX_WIDTH
            if max_height is None:
                max_height = settings.UPLOAD.IMAGE_MAX_HEIGHT
            if quality is None:
                quality = settings.UPLOAD.IMAGE_QUALITY

            # Check if image exists
            if not os.path.exists(image_path):
                logging.error(f"Image not found: {image_path}")
                return image_path

            # Open image
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode in ('RGBA', 'LA', 'P'):
                    img = img.convert('RGB')

                # Resize if needed
                if img.width > max_width or img.height > max_height:
                    img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

                # Generate output path
                base, ext = os.path.splitext(image_path)
                output_path = f"{base}.{format}"

                # Save optimized image
                save_kwargs = {'quality': quality, 'optimize': True}
                if format.lower() == 'webp':
                    save_kwargs['method'] = 6

                img.save(output_path, format.upper(), **save_kwargs)

                # Delete original if different format
                if output_path != image_path and os.path.exists(image_path):
                    os.remove(image_path)

                return output_path

        except ImportError:
            logging.warning("PIL not installed. Image optimization skipped.")
            return image_path
        except Exception as e:
            logging.error(f"Image optimization failed: {str(e)}")
            return image_path

    @staticmethod
    def create_thumbnail(image_path: str,
                         size: Tuple[int, int] = None,
                         format: str = 'webp') -> Optional[str]:
        """Create thumbnail image"""
        try:
            from PIL import Image

            if size is None:
                size = settings.UPLOAD.THUMBNAIL_SIZE

            if not os.path.exists(image_path):
                logging.error(f"Image not found: {image_path}")
                return None

            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode in ('RGBA', 'LA', 'P'):
                    img = img.convert('RGB')

                # Create thumbnail
                img.thumbnail(size, Image.Resampling.LANCZOS)

                # Generate thumbnail path
                base, ext = os.path.splitext(os.path.basename(image_path))
                thumb_dir = os.path.join(os.path.dirname(image_path), 'thumbnails')
                os.makedirs(thumb_dir, exist_ok=True)

                thumb_path = os.path.join(thumb_dir, f"{base}_thumb.{format}")

                # Save thumbnail
                img.save(thumb_path, format.upper(), quality=85, optimize=True)

                return thumb_path

        except ImportError:
            logging.warning("PIL not installed. Thumbnail creation skipped.")
            return None
        except Exception as e:
            logging.error(f"Thumbnail creation failed: {str(e)}")
            return None

    @staticmethod
    def get_image_info(image_path: str) -> Dict[str, Any]:
        """Get image metadata"""
        try:
            from PIL import Image

            with Image.open(image_path) as img:
                return {
                    'width': img.width,
                    'height': img.height,
                    'format': img.format,
                    'mode': img.mode,
                    'size': os.path.getsize(image_path)
                }
        except ImportError:
            return {'error': 'PIL not installed'}
        except Exception as e:
            logging.error(f"Failed to get image info: {str(e)}")
            return {}

    @staticmethod
    def resize_image(image_path: str, width: int, height: int) -> Optional[str]:
        """Resize image to specific dimensions"""
        try:
            from PIL import Image

            if not os.path.exists(image_path):
                return None

            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode in ('RGBA', 'LA', 'P'):
                    img = img.convert('RGB')

                # Resize with high quality
                img = img.resize((width, height), Image.Resampling.LANCZOS)

                # Save resized image
                base, ext = os.path.splitext(image_path)
                resized_path = f"{base}_resized{ext}"

                img.save(resized_path, quality=85, optimize=True)

                return resized_path

        except ImportError:
            return None
        except Exception as e:
            logging.error(f"Image resize failed: {str(e)}")
            return None
