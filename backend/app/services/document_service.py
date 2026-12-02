import asyncio
import logging
import os
from io import BytesIO
from typing import Dict, Optional, Tuple, List

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


from app.services.llm_clients import LLMManager

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

TEMPLATES = {
    "complaint": {
        "title": "COMPLAINT",
        "court": "IN THE COURT OF THE HONOURABLE ____________________\nAT ____________________",
        "parties": "{name}\nComplainant\n\nVersus\n\n____________________\nRespondent",
        "prayer_heading": "PRAYER",
        "verification_template": (
            "VERIFICATION\n\n"
            "I, {name}, aged _________________ years, "
            "resident of {address}, do hereby solemnly affirm and state that the contents of this "
            "complaint are true to the best of my knowledge and belief and nothing material has been "
            "concealed herein.\n\nPlace: ____________________\nDate: _________________\n\nSignature: ____________________\n"
        )
    },
    "affidavit": {
        "title": "AFFIDAVIT",
        "court": "",
        "parties": "{name}\nAffiant",
        "prayer_heading": "DEPONENT'S STATEMENT",
        "verification_template": (
            "VERIFICATION\n\n"
            "I, {name}, aged _________________ years, "
            "resident of {address}, do hereby solemnly affirm on oath that the contents of this affidavit "
            "are true and correct to the best of my knowledge and belief.\n\nPlace: ____________________\nDate: _________________\n\nSignature: ____________________\n"
        )
    },
    "notice": {
        "title": "LEGAL NOTICE",
        "court": "",
        "parties": "{name}\nSender\n\nVersus\n\n____________________\nRecipient",
        "prayer_heading": "NOTICE",
        "verification_template": (
            "Place: ____________________\nDate: _________________\n\nSignature: ____________________\n"
        )
    },
    "fir": {
        "title": "FIRST INFORMATION REPORT (FIR) - TEMPLATE",
        "court": "",
        "parties": "{name}\nComplainant",
        "prayer_heading": "DETAILS OF INCIDENT",
        "verification_template": (
            "VERIFICATION\n\n"
            "I, {name}, resident of {address}, "
            "do hereby state that the facts mentioned above are true to the best of my knowledge.\n\nPlace: ____________________\nDate: _________________\n\nSignature: ____________________\n"
        )
    },
    "agreement": {
        "title": "AGREEMENT",
        "court": "",
        "parties": "{name}\nParty A\n\nAND\n\n____________________\nParty B",
        "prayer_heading": "TERMS AND CONDITIONS",
        "verification_template": (
            "IN WITNESS WHEREOF, the parties hereto have executed this Agreement on the day and year first above written.\n\nPlace: ____________________\nDate: _________________\n\nSignatures:\nParty A: ____________________\nParty B: ____________________\n"
        )
    },
    "consumer_complaint": {
        "title": "CONSUMER COMPLAINT",
        "court": "BEFORE THE CONSUMER FORUM AT ____________________",
        "parties": "{name}\nComplainant\n\nVersus\n\n____________________\nOpposite Party",
        "prayer_heading": "RELIEF SOUGHT",
        "verification_template": (
            "VERIFICATION\n\n"
            "I, {name}, resident of {address}, do hereby verify that the facts mentioned above are true and correct.\n\nPlace: ____________________\nDate: _________________\n\nSignature: ____________________\n"
        )
    },
    "petition": {
        "title": "PETITION",
        "court": "IN THE COURT OF ____________________",
        "parties": "{name}\nPetitioner",
        "prayer_heading": "PRAYER",
        "verification_template": (
            "VERIFICATION\n\n"
            "I, {name}, resident of {address}, do hereby verify that the contents stated above are true and correct.\n\nPlace: ____________________\nDate: _________________\n\nSignature: ____________________\n"
        )
    },
    "contract": {
        "title": "CONTRACT AGREEMENT",
        "court": "",
        "parties": "{name}\nFirst Party\n\nAND\n\n____________________\nSecond Party",
        "prayer_heading": "TERMS OF CONTRACT",
        "verification_template": (
            "IN WITNESS WHEREOF, both parties have signed this contract.\n\nPlace: ____________________\nDate: _________________\n\nFirst Party: ____________________\nSecond Party: ____________________\n"
        )
    }
}

def register_unicode_font():
    """
    Try to register a known Unicode font (DejaVuSans) for Indian language support.
    Falls back to Helvetica if not available.
    """
    font_paths = [
        'DejaVuSans.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 
        'C:\\Windows\\Fonts\\DejaVuSans.ttf',  
        '/System/Library/Fonts/Supplemental/DejaVuSans.ttf', 
        '/Library/Fonts/DejaVuSans.ttf', 
    ]
    
    for font_path in font_paths:
        try:
            if os.path.exists(font_path):
                pdfmetrics.registerFont(TTFont('DejaVuSans', font_path))
                logger.info(f"✅ Registered DejaVuSans font from: {font_path}")
                return 'DejaVuSans'
        except Exception as e:
            logger.debug(f"Failed to load font from {font_path}: {e}")
            continue
    
    
    logger.warning("⚠️ DejaVuSans.ttf not found. Using Helvetica (may not support all unicode).")
    return 'Helvetica'



class DocumentService:
    def __init__(self):
        try:
            self.llm = LLMManager()
            self.unicode_font = register_unicode_font()
            logger.info(f"✅ DocumentService initialized with font: {self.unicode_font}")
        except Exception as e:
            logger.error(f"❌ Error initializing DocumentService: {e}", exc_info=True)
            raise

    
    async def _generate_fact_paragraphs(self, document_type: str, user_query: str, metadata: Dict[str, str]) -> str:
        """
        Ask the LLM to produce only the numbered fact paragraphs for the given document type.
        We intentionally restrict the LLM to facts only to keep formatting deterministic.
        """
        try:
            prompt = (
                f"You are an assistant that writes concise numbered fact paragraphs for an Indian "
                f"{document_type}. Write ONLY the numbered paragraphs (1., 2., 3., ...). "
                f"Do NOT include heading, parties, court name, prayer, verification or signature. "
                f"User input / Case details: {user_query}\n\n"
                f"Additional metadata: {metadata}\n\n"
                "Write clear legal-fact style paragraphs. Produce 4–8 paragraphs depending on the detail."
            )
            
            logger.info("🔄 Requesting LLM to generate fact paragraphs...")
            text, provider = await self.llm.generate_text(prompt)
            
            if not text or len(text.strip()) < 10:
                logger.warning("⚠️ LLM returned insufficient facts, using fallback")
                raise RuntimeError("LLM returned empty or insufficient fact paragraphs")
            
            logger.info(f"✅ LLM generated facts using {provider}: {len(text)} chars")
            return text.strip()
            
        except Exception as e:
            logger.error(f"❌ LLM error generating facts: {e}", exc_info=True)
            
            sentences = [s.strip() for s in user_query.split('.') if s.strip() and len(s.strip()) > 10]
            if sentences:
                fallback_paragraphs = "\n".join([f"{i+1}. {s}." for i, s in enumerate(sentences[:6])])
            else:
                fallback_paragraphs = f"1. {user_query}\n2. [Additional details to be provided]"
            
            logger.info(f"📝 Using fallback paragraphs: {len(fallback_paragraphs)} chars")
            return fallback_paragraphs


    def _normalize_fact_paragraphs(self, facts_text: str) -> List[str]:
        """
        Ensure facts_text becomes a list of numbered paragraphs.
        Accepts:
            "1. Something\n2. Another" OR "Sentence one. Sentence two." etc.
        Returns list of paragraphs like ["1. ...", "2. ..."]
        """
        try:
            lines = [ln.strip() for ln in facts_text.splitlines() if ln.strip()]
            numbered = []

            
            if lines and any(ln[0].isdigit() for ln in lines[:3] if ln):
                for ln in lines:
                    if ln and ln[0].isdigit():
                        numbered.append(ln)
                if numbered:
                    logger.info(f"✅ Normalized {len(numbered)} pre-numbered paragraphs")
                    return numbered

            
            import re
            sentences = re.split(r'(?<=[\.\?\!])\s+', " ".join(lines))
            count = 1
            for s in sentences:
                s = s.strip()
                if not s or len(s) < 10:
                    continue
                numbered.append(f"{count}. {s}")
                count += 1
                if count > 12:  
                    break
            
            if not numbered:
                numbered = ["1. The facts of the case are as described above.", 
                           "2. [Additional details to be provided]"]
            
            logger.info(f"✅ Created {len(numbered)} numbered paragraphs")
            return numbered
            
        except Exception as e:
            logger.error(f"❌ Error normalizing paragraphs: {e}", exc_info=True)
            return ["1. The facts of the case are as described.", 
                   "2. [Additional details to be provided]"]


    def _render_pdf(self, title: str, template: Dict[str, str], facts_paragraphs: List[str], metadata: Dict[str, str]) -> bytes:
        """
        Render the final PDF using ReportLab with a deterministic template + facts inserted.
        Returns bytes.
        """
        try:
            logger.info(f"📄 Starting PDF rendering for: {title}")
            buffer = BytesIO()

            doc = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                rightMargin=0.75 * inch,
                leftMargin=1.0 * inch,
                topMargin=0.75 * inch,
                bottomMargin=0.75 * inch,
                title=title
            )

            styles = getSampleStyleSheet()

            
            heading_font = self.unicode_font
            normal_font = self.unicode_font

            court_heading_style = ParagraphStyle(
                'CourtHeading',
                parent=styles['Heading1'],
                fontName=heading_font,
                fontSize=12,
                alignment=TA_CENTER,
                leading=14,
                spaceAfter=8
            )

            title_style = ParagraphStyle(
                'TitleStyle',
                parent=styles['Heading2'],
                fontName=heading_font,
                fontSize=13,
                alignment=TA_CENTER,
                leading=15,
                spaceAfter=12
            )

            party_style = ParagraphStyle(
                'PartyStyle',
                parent=styles['Normal'],
                fontName=normal_font,
                fontSize=11,
                alignment=TA_CENTER,
                leading=14,
                spaceAfter=10
            )

            body_style = ParagraphStyle(
                'BodyStyle',
                parent=styles['BodyText'],
                fontName=normal_font,
                fontSize=11,
                leading=16,
                alignment=TA_JUSTIFY,
                spaceAfter=6
            )

            numbered_style = ParagraphStyle(
                'Numbered',
                parent=body_style,
                leftIndent=12,
                firstLineIndent=-8
            )

            prayer_style = ParagraphStyle(
                'Prayer',
                parent=body_style,
                leftIndent=12,
                spaceBefore=6,
                spaceAfter=6
            )

            verification_style = ParagraphStyle(
                'Verification',
                parent=body_style,
                spaceBefore=12,
                spaceAfter=6
            )

            story = []

            
            court_text = template.get("court", "").strip()
            if court_text:
                story.append(Paragraph(court_text.replace("\n", "<br/>"), court_heading_style))
                story.append(Spacer(1, 6))

            # Title
            story.append(Paragraph(template.get("title", title), title_style))
            story.append(Spacer(1, 6))

            
            try:
                parties_raw = template.get("parties", "").format(**metadata) if template.get("parties") else ""
            except KeyError as e:
                logger.warning(f"⚠️ Missing metadata key for parties: {e}")
                parties_raw = template.get("parties", "").format(name=metadata.get("name", "____________________"))
            
            if parties_raw:
                
                for block in parties_raw.split("\n\n"):
                    story.append(Paragraph(block.replace("\n", "<br/>"), party_style))
                    story.append(Spacer(1, 6))

            
            story.append(Spacer(1, 6))
            for p in facts_paragraphs:
                
                safe_p = p.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(safe_p, numbered_style))
                story.append(Spacer(1, 4))

            
            prayer_heading = template.get("prayer_heading")
            if prayer_heading:
                story.append(Spacer(1, 8))
                story.append(Paragraph(f"<b>{prayer_heading}</b>", title_style))
                story.append(Spacer(1, 4))

            
            default_prayer = metadata.get("relief_sought", "")
            if default_prayer:
                story.append(Paragraph(default_prayer, prayer_style))

            
            verification_template = template.get("verification_template", "")
            if verification_template:
                try:
                    verification_text = verification_template.format(**metadata)
                except Exception as e:
                    logger.warning(f"⚠️ Could not format verification: {e}")
                    verification_text = verification_template.format(
                        name=metadata.get("name", "____________________"),
                        address=metadata.get("address", "____________________")
                    )
                story.append(Spacer(1, 12))
                story.append(Paragraph(verification_text.replace("\n", "<br/>"), verification_style))

        
            if metadata.get("phone_number"):
                story.append(Spacer(1, 8))
                contact_style = ParagraphStyle('Contact', fontSize=10, fontName=normal_font, leading=12)
                contact_info = f"Contact: {metadata.get('phone_number')}"
                story.append(Paragraph(contact_info, contact_style))

            
            def add_page_number(canvas, doc_obj):
                page_num = canvas.getPageNumber()
                canvas.setFont(heading_font, 9)
                canvas.drawRightString(
                    A4[0] - 0.75 * inch,
                    0.75 * inch,
                    f"Page {page_num}"
                )

        
            logger.info("🔨 Building PDF document...")
            doc.build(
                story,
                onFirstPage=add_page_number,
                onLaterPages=add_page_number
            )

            pdf_bytes = buffer.getvalue()
            buffer.close()
            
            logger.info(f"✅ PDF rendered successfully: {len(pdf_bytes)} bytes")
            return pdf_bytes
            
        except Exception as e:
            logger.error(f"❌ PDF rendering failed: {e}", exc_info=True)
            raise RuntimeError(f"Failed to render PDF: {str(e)}")



    async def generate_document_text(
        self,
        document_type: str,
        user_query: str,
        metadata: Dict[str, str],
        user_id: Optional[int] = None,
        skip_analysis: bool = False
    ) -> Tuple[Optional[str], Optional[str], Optional[List[str]]]:
        """
        Returns (preview_text, feedback_message, missing_fields).

        preview_text: the full assembled plain-text document (template + facts) for preview.
        """
        try:
            logger.info(f"📝 Generating text preview for {document_type}")
            
            doc_type_key = document_type.lower().strip()
            template = TEMPLATES.get(doc_type_key)
            if not template:
                logger.warning(f"⚠️ Unknown document type: {doc_type_key}, using default template")
                template = {
                    "title": document_type.upper(),
                    "court": "",
                    "parties": "{name}",
                    "prayer_heading": "PRAYER",
                    "verification_template": "Place: ____________________\nDate: _________________\n\nSignature: ____________________\n"
                }

            
            if not skip_analysis:
                if not user_query or len(user_query.strip()) < 10:
                    return None, "Please provide a detailed description of the incident/purpose.", ["basic_description"]

            
            facts_text = await self._generate_fact_paragraphs(document_type, user_query, metadata)
            facts_paragraphs = self._normalize_fact_paragraphs(facts_text)

            
            try:
                parties_text = template.get("parties", "").format(**metadata)
                verification_text = template.get("verification_template", "").format(**metadata)
            except Exception as e:
                logger.warning(f"⚠️ Template formatting issue: {e}")
                parties_text = template.get("parties", "")
                verification_text = template.get("verification_template", "")

            
            preview_lines = []
            if template.get("court"):
                preview_lines.append(template.get("court"))
                preview_lines.append("")

            preview_lines.append(template.get("title", document_type.upper()))
            preview_lines.append("")

            if parties_text:
                preview_lines.append(parties_text)
                preview_lines.append("")

            preview_lines.append("FACTS:")
            preview_lines.extend(facts_paragraphs)
            preview_lines.append("")
            
            if template.get("prayer_heading"):
                preview_lines.append(template.get("prayer_heading"))
                if metadata.get("relief_sought"):
                    preview_lines.append(metadata.get("relief_sought"))
                preview_lines.append("")

            preview_lines.append("VERIFICATION:")
            preview_lines.append(verification_text)

            preview_text = "\n".join(preview_lines).strip()
            logger.info(f"✅ Preview text generated: {len(preview_text)} chars")
            return preview_text, None, None
            
        except Exception as e:
            logger.error(f"❌ Error generating document text: {e}", exc_info=True)
            return None, f"Error generating preview: {str(e)}", ["technical_error"]

 
    async def generate_document_pdf(
        self,
        document_type: str,
        user_query: str,
        metadata: Dict[str, str],
        user_id: Optional[int] = None,
        skip_analysis: bool = False
    ) -> bytes:
        """
        Full pipeline: generate facts (via LLM), build structured document and render PDF.
        Returns PDF bytes.
        """
        try:
            logger.info(f"🚀 Starting PDF generation pipeline for: {document_type}")
            logger.debug(f"Query length: {len(user_query)}, Metadata: {list(metadata.keys())}")

            doc_type_key = document_type.lower().strip()
            template = TEMPLATES.get(doc_type_key, TEMPLATES.get("complaint"))
            logger.info(f"📋 Using template: {doc_type_key}")

            
            facts_text = await self._generate_fact_paragraphs(document_type, user_query, metadata)
            facts_paragraphs = self._normalize_fact_paragraphs(facts_text)
            logger.info(f"📊 Facts: {len(facts_paragraphs)} paragraphs")

            
            title = f"{document_type.upper()}"

            pdf_bytes = self._render_pdf(title, template, facts_paragraphs, metadata)
            
            if not pdf_bytes or len(pdf_bytes) == 0:
                raise ValueError("PDF rendering produced empty output")
            
            logger.info(f"✅ PDF generation complete: {len(pdf_bytes)} bytes")
            return pdf_bytes
            
        except Exception as e:
            logger.error(f"❌ PDF generation failed: {str(e)}", exc_info=True)
            raise RuntimeError(f"Failed to generate PDF: {str(e)}")