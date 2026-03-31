"""
PPTX Export module
Generates PowerPoint "Competitive Benchmark Pack" reports
"""

import io
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
import plotly.graph_objects as go


class PPTXExporter:
    """Generates PPTX benchmark reports"""
    
    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir) if output_dir else Path.cwd()
        self.output_dir.mkdir(exist_ok=True)
        self.prs = None
    
    def create_presentation(self, title: str = "Competitive Benchmark Pack") -> Presentation:
        """Initialize a new presentation"""
        self.prs = Presentation()
        self.prs.slide_width = Inches(10)
        self.prs.slide_height = Inches(7.5)
        return self.prs
    
    def add_title_slide(self, title: str, subtitle: str = "", author: str = ""):
        """Add title slide"""
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])  # Blank layout
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor(31, 119, 180)  # Primary blue
        
        # Title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.5), Inches(9), Inches(1.5))
        title_frame = title_box.text_frame
        title_frame.word_wrap = True
        title_p = title_frame.paragraphs[0]
        title_p.text = title
        title_p.font.size = Pt(60)
        title_p.font.bold = True
        title_p.font.color.rgb = RGBColor(255, 255, 255)
        title_p.alignment = PP_ALIGN.CENTER
        
        # Subtitle
        if subtitle:
            subtitle_box = slide.shapes.add_textbox(Inches(0.5), Inches(4.2), Inches(9), Inches(1))
            subtitle_frame = subtitle_box.text_frame
            subtitle_p = subtitle_frame.paragraphs[0]
            subtitle_p.text = subtitle
            subtitle_p.font.size = Pt(24)
            subtitle_p.font.color.rgb = RGBColor(255, 255, 255)
            subtitle_p.alignment = PP_ALIGN.CENTER
        
        # Date
        date_box = slide.shapes.add_textbox(Inches(0.5), Inches(6.5), Inches(9), Inches(0.8))
        date_frame = date_box.text_frame
        date_p = date_frame.paragraphs[0]
        date_p.text = f"Generated: {datetime.now().strftime('%B %d, %Y')}"
        date_p.font.size = Pt(14)
        date_p.font.color.rgb = RGBColor(200, 200, 200)
        date_p.alignment = PP_ALIGN.CENTER
    
    def add_content_slide(self, title: str, content_elements: List[Dict]) -> None:
        """
        Add a content slide with flexible layout
        
        content_elements: List of dicts with 'type' and data
        e.g., [
            {'type': 'text', 'text': 'Key finding...', 'level': 0},
            {'type': 'bullet', 'text': 'Point 1'},
            {'type': 'bullet', 'text': 'Point 2'},
            {'type': 'chart', 'figure': plotly_fig}
        ]
        """
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])  # Blank
        
        # Background
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor(248, 249, 250)
        
        # Title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.6))
        title_frame = title_box.text_frame
        title_p = title_frame.paragraphs[0]
        title_p.text = title
        title_p.font.size = Pt(40)
        title_p.font.bold = True
        title_p.font.color.rgb = RGBColor(31, 119, 180)
        
        # Content
        y_pos = 1.2
        for element in content_elements:
            elem_type = element.get('type')
            
            if elem_type == 'text':
                text_box = slide.shapes.add_textbox(Inches(0.7), Inches(y_pos), Inches(8.6), Inches(0.8))
                text_frame = text_box.text_frame
                text_frame.word_wrap = True
                text_p = text_frame.paragraphs[0]
                text_p.text = element.get('text', '')
                text_p.font.size = Pt(14)
                text_p.font.color.rgb = RGBColor(52, 58, 64)
                level = element.get('level', 0)
                text_p.level = level
                y_pos += 0.8
            
            elif elem_type == 'bullet':
                text_box = slide.shapes.add_textbox(Inches(1.0), Inches(y_pos), Inches(8.3), Inches(0.6))
                text_frame = text_box.text_frame
                text_frame.word_wrap = True
                text_p = text_frame.paragraphs[0]
                text_p.text = element.get('text', '')
                text_p.font.size = Pt(12)
                text_p.font.color.rgb = RGBColor(52, 58, 64)
                text_p.level = 0
                y_pos += 0.6
            
            elif elem_type == 'stat':
                # Key stat card
                stat_box = slide.shapes.add_textbox(Inches(0.7 + (element.get('column', 0) * 2.8)), 
                                                     Inches(y_pos), Inches(2.5), Inches(0.8))
                stat_frame = stat_box.text_frame
                stat_frame.word_wrap = True
                stat_value_p = stat_frame.paragraphs[0]
                stat_value_p.text = str(element.get('value', ''))
                stat_value_p.font.size = Pt(24)
                stat_value_p.font.bold = True
                stat_value_p.font.color.rgb = RGBColor(31, 119, 180)
                
                stat_label_p = stat_frame.add_paragraph()
                stat_label_p.text = element.get('label', '')
                stat_label_p.font.size = Pt(10)
                stat_label_p.font.color.rgb = RGBColor(100, 100, 100)
    
    def add_chart_slide(self, title: str, plotly_figure: go.Figure) -> None:
        """Add a slide with a Plotly chart"""
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        
        # Background
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor(248, 249, 250)
        
        # Title
        title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.6))
        title_frame = title_box.text_frame
        title_p = title_frame.paragraphs[0]
        title_p.text = title
        title_p.font.size = Pt(40)
        title_p.font.bold = True
        title_p.font.color.rgb = RGBColor(31, 119, 180)
        
        # Convert Plotly fig to image
        try:
            img_bytes = plotly_figure.to_image(format="png", width=1000, height=600)
            image_stream = io.BytesIO(img_bytes)
            slide.shapes.add_picture(image_stream, Inches(0.5), Inches(1.2), width=Inches(9))
        except Exception as e:
            # Fallback: add error text
            error_box = slide.shapes.add_textbox(Inches(1), Inches(3), Inches(8), Inches(2))
            error_frame = error_box.text_frame
            error_p = error_frame.paragraphs[0]
            error_p.text = f"[Chart unavailable: {str(e)}]"
            error_p.font.size = Pt(14)
            error_p.font.italic = True
    
    def save(self, filename: str = None) -> Path:
        """Save presentation to file"""
        if not filename:
            filename = f"CompetitiveBenchmark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pptx"
        
        filepath = self.output_dir / filename
        self.prs.save(str(filepath))
        return filepath
    
    def generate_benchmark_pack(
        self,
        devices: Dict,
        teardown_metrics: Dict,
        market_data: Dict,
        charts: Dict = None
    ) -> Path:
        """
        Generate complete benchmark report
        
        devices: Dict of device data
        teardown_metrics: Dict of calculated metrics
        market_data: Market analysis data
        charts: Optional dict of pre-generated Plotly figures
        """
        self.create_presentation("Competitive Benchmark Pack")
        
        # Slide 1: Title
        self.add_title_slide(
            "Competitive Benchmark Pack",
            "Teardown & Market Analysis"
        )
        
        # Slide 2: Executive Summary
        self.add_content_slide(
            "Executive Summary",
            [
                {'type': 'text', 'text': 'Key Findings:', 'level': 0},
                {'type': 'bullet', 'text': f"Analysis covers {len(devices)} devices across {len(set(d.get('category') for d in devices.values()))} categories"},
                {'type': 'bullet', 'text': "Teardown complexity ranges from budget-friendly to high-complexity enterprise"},
                {'type': 'bullet', 'text': "Market segmentation reveals pricing-to-feature correlation"},
            ]
        )
        
        # Slide 3: Market Overview (if chart available)
        if charts and 'market_scatter' in charts:
            self.add_chart_slide("Market Positioning", charts['market_scatter'])
        else:
            self.add_content_slide(
                "Market Overview",
                [
                    {'type': 'text', 'text': 'Device Market Landscape', 'level': 0},
                    {'type': 'bullet', 'text': 'Price range analysis and spec-to-cost ratios'},
                    {'type': 'bullet', 'text': 'Category-based competitive positioning'},
                ]
            )
        
        # Slide 4: Teardown Complexity
        if charts and 'complexity_bars' in charts:
            self.add_chart_slide("Teardown Complexity Comparison", charts['complexity_bars'])
        
        # Slide 5: Common Tools & Verbs
        if charts and 'tools_histogram' in charts:
            self.add_chart_slide("Most Common Teardown Tools", charts['tools_histogram'])
        
        # Slide 6: Conclusions
        self.add_content_slide(
            "Conclusions & Recommendations",
            [
                {'type': 'text', 'text': 'Key Takeaways:', 'level': 0},
                {'type': 'bullet', 'text': 'Complexity correlates with device integration level'},
                {'type': 'bullet', 'text': 'Premium devices require specialized tools and expertise'},
                {'type': 'bullet', 'text': 'Standard tools (screwdrivers, heat guns, pry tools) are universal'},
                {'type': 'text', 'text': '', 'level': 0},
                {'type': 'text', 'text': 'Next Steps:', 'level': 0},
                {'type': 'bullet', 'text': 'Validate findings with field testing'},
                {'type': 'bullet', 'text': 'Incorporate supply chain cost analysis'},
                {'type': 'bullet', 'text': 'Track design evolution over time'},
            ]
        )
        
        return self.save()
