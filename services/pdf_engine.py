import hashlib
import os

# ── OPENSSL MD5 HOTFIX ───────────────────────────────────────────
# Fixes 'usedoffsecurity' / 'usedforsecurity' invalid keyword error 
# caused by newer Python 3.10+ / OpenSSL 3.0+ environments.
_original_md5 = hashlib.md5
def patched_md5(*args, **kwargs):
    kwargs.pop('usedforsecurity', None)
    kwargs.pop('usedoffsecurity', None)
    return _original_md5(*args, **kwargs)
hashlib.md5 = patched_md5
# ─────────────────────────────────────────────────────────────────

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

class PDFEngine:

    # ── Color Palette: Warm Burgundy / Gold ──────────────────────────
    HEADER_BG       = colors.HexColor("#4a0e0e")
    HEADER_TEXT     = colors.HexColor("#fdf6e3")
    ACCENT_COLOR    = colors.HexColor("#7b1c1c")
    TABLE_HEADER_BG = colors.HexColor("#fdf0d5")
    DISCLAIMER_AMB  = colors.HexColor("#b45309")
    BANK_BAR_BG     = colors.HexColor("#fef9ee")
    LINE_COLOR      = colors.HexColor("#7b1c1c")

    LW = 0.8  # uniform line width everywhere

    @staticmethod
    def _sl(c):
        c.setStrokeColor(PDFEngine.LINE_COLOR)
        c.setLineWidth(PDFEngine.LW)

    @staticmethod
    def _lv(c, x, y, label, value, label_size=11, value_size=11):
        """Draw bold label then normal value, returns x after value."""
        c.setFont("Helvetica-Bold", label_size)
        c.setFillColor(colors.black)
        c.drawString(x, y, label)
        lw = c.stringWidth(label, "Helvetica-Bold", label_size)
        c.setFont("Helvetica", value_size)
        c.drawString(x + lw, y, str(value))
        return x + lw + c.stringWidth(str(value), "Helvetica", value_size)

    @staticmethod
    def _split_text(c, text, font_name, font_size, max_width):
        c.setFont(font_name, font_size)
        words = str(text).split()
        lines = []
        curr = ""
        for w in words:
            test = curr + " " + w if curr else w
            if c.stringWidth(test, font_name, font_size) <= max_width:
                curr = test
            else:
                if curr: lines.append(curr)
                curr = w
        if curr: lines.append(curr)
        return lines if lines else [""]

    @staticmethod
    def _draw_wrapped_text(c, text, x, y, font_name, font_size, max_width, line_height=12, center=False):
        c.setFont(font_name, font_size)
        lines = PDFEngine._split_text(c, str(text), font_name, font_size, max_width)
        current_y = y
        for line in lines:
            if center:
                c.drawCentredString(x, current_y, line)
            else:
                c.drawString(x, current_y, line)
            current_y -= line_height
        return current_y

    @staticmethod
    def generate_invoice(firm_config, inv_data, output_path, logo_path=None):
        """Generates an A4 invoice with full transactional metadata and custom logos."""
        width, height = A4
        c = canvas.Canvas(output_path, pagesize=A4)
        sl = lambda: PDFEngine._sl(c)
        lv = lambda x, y, lbl, val, ls=11, vs=11: PDFEngine._lv(c, x, y, lbl, val, ls, vs)

        margin       = 14
        inner_left   = margin
        inner_right  = width - margin
        inner_top    = height - margin
        inner_bottom = margin
        inner_w      = inner_right - inner_left
        
        # GLOBAL ALIGNMENT X: Matches Info Block, Broker Block, Table Capacity Col, and Financial Margin
        DIVIDER_X = inner_left + (inner_w * 0.55)

        # ================================================================
        # SECTION 1: TOP HEADER BAR
        # ================================================================
        hh = 46
        hb = inner_top - hh
        c.setFillColor(PDFEngine.HEADER_BG)
        c.rect(inner_left, hb, inner_w, hh, fill=1, stroke=0)
        sl(); c.line(inner_left, hb, inner_right, hb)

        c.setFillColor(PDFEngine.HEADER_TEXT)
        lx, ly = inner_left + 8, inner_top - 14
        for label, key in [("GSTIN No. ", 'gstin'), ("FSSAI: ", 'fssai'), ("MANDI MAAN No. ", 'mandi_no')]:
            c.setFont("Helvetica-Bold", 9); c.drawString(lx, ly, label)
            lw = c.stringWidth(label, "Helvetica-Bold", 9)
            c.setFont("Helvetica", 9); c.drawString(lx + lw, ly, firm_config.get(key, ''))
            ly -= 13

        rx, ry = inner_right - 8, inner_top - 14
        
        def header_right(label, val, y):
            c.setFont("Helvetica", 9)
            vw = c.stringWidth(val, "Helvetica", 9)
            c.drawRightString(rx, y, val)
            c.setFont("Helvetica-Bold", 9)
            c.drawRightString(rx - vw, y, label)

        header_right("Mobile No.: ", firm_config.get('phone', ''), ry)
        for key in ['phone2', 'phone3']:
            v = firm_config.get(key, '')
            if v:
                ry -= 13
                c.setFont("Helvetica", 9); c.drawRightString(rx, ry, v)

        # ================================================================
        # SECTION 2: COMPANY NAME BLOCK (Updated with logo_path execution)
        # ================================================================
     # ================================================================
        # SECTION 2: COMPANY NAME BLOCK (Fixed: No Cropping & No Disappearing)
        # ================================================================
        ch = 76; cb = hb - ch
        c.setFillColor(colors.white)
        c.rect(inner_left, cb, inner_w, ch, fill=1, stroke=0)
        sl(); c.line(inner_left, cb, inner_right, cb)

        # 1. Set baseline layout defaults (if no logo exists)
        cx_mid = width / 2.0
        cy = hb - 12
        text_max_w = inner_w - 40 

        # 2. Safely read, scale, and render the logo dynamically
        if logo_path and os.path.exists(logo_path):
            from reportlab.lib.utils import ImageReader
            
            # Read the real image file dimensions
            img = ImageReader(logo_path)
            img_w, img_h = img.getSize()
            
            # Target height increased by 2px (60 + 2 = 62)
            logo_h = 62
            # Mathematically scale width to prevent stretching, distortion, or cropping
            logo_w = (img_w / img_h) * logo_h
            
            logo_margin = 15
            logo_x = inner_left + logo_margin
            logo_y = cb + (ch - logo_h) / 2.0  # Perfectly centers vertically inside the 76px bar
            
            # Draw the image using the exact calculated dimensions
            c.drawImage(img, logo_x, logo_y, width=logo_w, height=logo_h, mask='auto')
            
            # --- DYNAMIC TEXT RE-ALIGNMENT ---
            # Calculate where the text region should start safely to the right of the logo
            text_start_x = logo_x + logo_w + 15
            
            # Recalculate the center point using only the remaining space
            cx_mid = text_start_x + (inner_right - text_start_x) / 2.0
            
            # Keep text wrapped safely within the remaining right-side boundaries
            text_max_w = (inner_right - text_start_x) - 20

        # 3. Draw company text using the layout-aware center point
        c.setFillColor(PDFEngine.ACCENT_COLOR)
        c.setFont("Helvetica-Bold", 24); cy -= 20
        c.drawCentredString(cx_mid, cy, firm_config.get('firm_name', 'FIRM NAME').upper())
        cy -= 16

        esub = firm_config.get('english_subtitle', '')
        if esub:
            c.setFont("Helvetica-BoldOblique", 11)
            c.setFillColor(colors.HexColor("#5a2020"))
            c.drawCentredString(cx_mid, cy, esub); cy -= 14

        c.setFillColor(colors.HexColor("#3a3030"))
        addr  = firm_config.get('address', '')
        cityv = firm_config.get('city', '')
        aline = f"{addr}, {cityv}" if cityv else addr
        if aline:
            PDFEngine._draw_wrapped_text(c, aline, cx_mid, cy, "Helvetica-Bold", 9, text_max_w, line_height=11, center=True)
            
        # ================================================================
        # SECTION 3: INVOICE INFO BLOCK
        # ================================================================
        ib_h = 66; ib_top = cb; ib_bot = ib_top - ib_h

        sl()
        c.line(DIVIDER_X, ib_top, DIVIDER_X, ib_bot)
        c.line(inner_left, ib_bot, inner_right, ib_bot)
        
        c.line(inner_left, ib_top - 22, inner_right, ib_top - 22)
        c.line(DIVIDER_X, ib_top - 44, inner_right, ib_top - 44)

        # Left panel
        ix, iy = inner_left + 10, ib_top - 16
        dv = inv_data.get('date', '') or inv_data.get('bill_date', '')
        try:
            fd = f"{dv[:2]}-{dv[2:4]}-{dv[4:]}" if (len(dv)==8 and dv.isdigit()) else dv
        except: fd = dv

        lv(ix, iy, " Bill Date: ", fd)
        iy -= 22; lv(ix, iy, "To: ", inv_data.get('party', ''))
        iy -= 18
        c.setFont("Helvetica", 10); c.setFillColor(colors.black)
        c.drawString(ix + 28, iy, inv_data.get('city', ''))

        # Right panel
        rx2, ry2 = DIVIDER_X + 10, ib_top - 16
        lv(rx2, ry2, "Bill No.:  ", inv_data.get('bill_no', ''))
        ry2 -= 22; lv(rx2, ry2, "GSTIN No.: ", inv_data.get('buyer_gstin', ''))
        ry2 -= 22; lv(rx2, ry2, "No.:  ", inv_data.get('extra_no', ''))

        # ================================================================
        # SECTION 3B: BROKER & DEAL DATE BLOCK
        # ================================================================
        bb_h = 24
        bb_top = ib_bot
        bb_bot = bb_top - bb_h
        
        sl()
        c.line(inner_left, bb_bot, inner_right, bb_bot)
        c.line(DIVIDER_X, bb_top, DIVIDER_X, bb_bot)
        
        # Left Panel (Broker)
        bx, by = inner_left + 10, bb_top - 16
        lv(bx, by, "Broker: ", inv_data.get('broker', ''))
        
        # Right Panel (Deal Date)
        bx2, by2 = DIVIDER_X + 10, bb_top - 16
        
        raw_deal = inv_data.get('deal_date', '')
        if not raw_deal:
            deal_date_val = fd
        else:
            try:
                deal_date_val = f"{raw_deal[:2]}-{raw_deal[2:4]}-{raw_deal[4:]}" if (len(raw_deal)==8 and raw_deal.isdigit()) else raw_deal
            except:
                deal_date_val = raw_deal

        lv(bx2, by2, "Deal Date: ", deal_date_val)

        # ================================================================
        # SECTION 4: ITEMS TABLE
        # ================================================================
        tt = bb_bot; thh = 26
        col_w  = [0.25, 0.15, 0.08, 0.07, 0.09, 0.08, 0.10, 0.18]
        col_names = ["Item\nName", "Packing\nName", "HSN\nCode", "Total\nBags", "Capacity\n(Kg)", "Weight\n(Qt)", "Rate\n(Rs/Qt)", "Amount\n(Rs)"]
        cx_list = [inner_left]
        for w in col_w: cx_list.append(cx_list[-1] + inner_w * w)

        raw_items = inv_data.get('items', None)
        rows = []
        if raw_items and isinstance(raw_items, list):
            for it in raw_items:
                if str(it.get('item', '')).strip():
                    rows.append([
                        str(it.get('item','')), str(it.get('brand_name','')), str(it.get('hsn_code','')),
                        str(it.get('qty','')),  str(it.get('capacity','')),
                        f"{float(it.get('weight',0)):.2f}",
                        f"{float(it.get('rate',0)):.2f}",
                        f"{float(it.get('amount',0)):.2f}",
                    ])

        wrapped_rows = []
        row_heights = []
        for row in rows:
            wrapped_row = []
            max_lines = 1
            for ci, val in enumerate(row):
                max_w_cell = (cx_list[ci+1] - cx_list[ci]) - 6
                lines = PDFEngine._split_text(c, val, "Helvetica", 10, max_w_cell)
                max_lines = max(max_lines, len(lines))
                wrapped_row.append(lines)
            wrapped_rows.append(wrapped_row)
            row_heights.append(max_lines * 14 + 10)

        c.setFillColor(PDFEngine.TABLE_HEADER_BG)
        c.rect(inner_left, tt - thh, inner_w, thh, fill=1, stroke=0)
        sl()
        c.line(inner_left, tt, inner_right, tt)
        c.line(inner_left, tt - thh, inner_right, tt - thh)

        c.setFillColor(PDFEngine.ACCENT_COLOR)
        c.setFont("Helvetica-Bold", 10)
        for i, name in enumerate(col_names):
            cc = (cx_list[i] + cx_list[i+1]) / 2.0
            parts = name.split('\n')
            if len(parts) == 2:
                c.drawCentredString(cc, tt - 11, parts[0])
                c.drawCentredString(cc, tt - 21, parts[1])
            else:
                c.drawCentredString(cc, tt - 17, parts[0])

        ry_current = tt - thh
        for ri, row in enumerate(wrapped_rows):
            rh = row_heights[ri]
            if ri % 2 == 1:
                c.setFillColor(colors.HexColor("#fff8ee"))
                c.rect(inner_left, ry_current - rh, inner_w, rh, fill=1, stroke=0)
            sl(); c.line(inner_left, ry_current - rh, inner_right, ry_current - rh)
            
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 10)
            for ci, lines in enumerate(row):
                cc = (cx_list[ci] + cx_list[ci+1]) / 2.0
                y_text = ry_current - 14
                for line in lines:
                    if ci == 0:
                        c.drawString(cx_list[ci] + 5, y_text, line)
                    else:
                        c.drawCentredString(cc, y_text, line)
                    y_text -= 14
            ry_current -= rh

        tb = ry_current - 70
        sl()
        for x in cx_list[1:-1]: 
            c.line(x, tt, x, tb)
        c.line(inner_left, tb, inner_right, tb)

        # ================================================================
        # SECTION 5: DISPATCH & FINANCIAL SUMMARY 
        # ================================================================
        dispatch_h = 196
        lt = tb; lb = lt - dispatch_h
        sl(); c.line(DIVIDER_X, lt, DIVIDER_X, lb)

        # Dispatch Details
        dlx, dly = inner_left + 10, lt - 16
        c.setFont("Helvetica-Bold", 11); c.setFillColor(colors.black)
        c.drawString(dlx, dly, "Dispatch Details")
        
        dly -= 24  
        dly -= 20; lv(dlx, dly, "➥ Vehicle No.:  ", inv_data.get('truck', ''))
        dly -= 18; lv(dlx, dly, "➥ Transporter:  ", inv_data.get('transporter', ''))
        dly -= 18
        adv_x = lv(dlx, dly, "➥ Freight (Paid by Manufacturer) Rs.:  ", str(inv_data.get('freight_rs', 0))) + 12
        lv(adv_x, dly, "Adv.:  ", str(inv_data.get('freight_advance', 0)))
        
        dly -= 18; lv(dlx, dly, "➥ Driver:  ", inv_data.get('driver', ''))
        dly -= 18; lv(dlx, dly, "➥ D.L. No.:  ", inv_data.get('dl_no', ''))
        dly -= 18; lv(dlx, dly, "➥ Driver Mobile:  ", inv_data.get('driver_mobile', ''))

        # Financial Summary
        flbl_x, fval_x, fry = DIVIDER_X + 8, inner_right - 10, lt - 16
        def dfr(label, value, y, tint=False):
            if tint:
                c.setFillColor(PDFEngine.TABLE_HEADER_BG)
                c.rect(DIVIDER_X, y - 5, inner_right - DIVIDER_X, 18, fill=1, stroke=0)
                sl()
                c.line(DIVIDER_X, y + 13, DIVIDER_X, y - 5)
                c.line(inner_right, y + 13, inner_right, y - 5)
            c.setFont("Helvetica-Bold", 10); c.setFillColor(PDFEngine.ACCENT_COLOR)
            c.drawString(flbl_x, y, label)
            c.setFont("Helvetica", 10); c.setFillColor(colors.black)
            c.drawRightString(fval_x, y, str(value))
            sl(); c.line(DIVIDER_X, y - 6, inner_right, y - 6)
            return y - 17

        amt   = sum(float(it.get('amount', 0)) for it in inv_data.get('items', [])) if inv_data.get('items') else float(inv_data.get('amount', 0))
        cp    = float(inv_data.get('cgst_pct', 0))
        sp_   = float(inv_data.get('sgst_pct', 0))
        ca    = (cp / 100.0) * amt
        sa    = (sp_ / 100.0) * amt
        ins   = float(inv_data.get('insurance_charge', 0))
        tc    = float(inv_data.get('transport_charges', 0))
        gross = amt + ca + sa + ins + tc
        net   = float(inv_data.get('grand_total', gross))

        fry = dfr(f"CGST %",          f"{cp:.2f}%  |  {ca:.2f}", fry)
        fry = dfr(f"SGST %",          f"{sp_:.2f}%  |  {sa:.2f}", fry)
        fry = dfr("Insurance Charge", f"{ins:.2f}", fry)
        fry = dfr("Transport Charge (Paid by Customer)",  f"{tc:.2f}",  fry)
        fry = dfr("Sub Total",        f"{amt:.2f}", fry)
        fry = dfr("Gross Total",      f"{gross:.2f}", fry)
        sl(); c.line(DIVIDER_X, fry - 3, inner_right, fry - 3) 
        fry = dfr("Net Total",        f"{net:.2f}", fry, tint=True)

        fry -= 6
        c.setFont("Helvetica-Bold", 9); c.setFillColor(PDFEngine.ACCENT_COLOR)
        c.drawString(flbl_x, fry, "Rs. ")
        rw = c.stringWidth("Rs. ", "Helvetica-Bold", 9)
        c.setFillColor(colors.black)
        PDFEngine._draw_wrapped_text(c, inv_data.get('total_words', ''), flbl_x + rw, fry, "Helvetica", 9, (inner_right - 10) - (flbl_x + rw), 11)

        sl(); c.line(inner_left, lb, inner_right, lb)

        # ================================================================
        # SECTION 6: BANK DETAILS BAR
        # ================================================================
        bank_h = 75
        bankt = lb; bankb = bankt - bank_h
        
        c.setFillColor(PDFEngine.BANK_BAR_BG)
        c.rect(inner_left, bankb, inner_w, bank_h, fill=1, stroke=0)

        bx_left = inner_left + 10
        by = bankt - 16
        c.setFont("Helvetica-Bold", 11); c.setFillColor(PDFEngine.ACCENT_COLOR)
        c.drawString(bx_left, by, "Payment Details:")
        
        by -= 16
        c.setFont("Helvetica-Bold", 10); c.setFillColor(colors.black)
        c.drawString(bx_left, by, "Pay via:")
        
        by -= 18
        c.setFont("Helvetica", 10)
        c.drawString(bx_left, by, "Cash           Cheque           UPI")

        bx_right = DIVIDER_X
        by_right = bankt - 14
        details = [
            ("1. Bank Name: ", firm_config.get('bank_name', '')),
            ("2. Branch name: ", firm_config.get('bank_branch', 'Katni - Main Branch')),
            ("3. Account No.: ", firm_config.get('bank_account', '')),
            ("4. IFSC Code: ", firm_config.get('bank_ifsc', ''))
        ]
        for lbl, val in details:
            c.setFont("Helvetica-Bold", 9); c.setFillColor(PDFEngine.ACCENT_COLOR)
            c.drawString(bx_right, by_right, lbl)
            lw = c.stringWidth(lbl, "Helvetica-Bold", 9)
            
            c.setFillColor(colors.black)
            next_y = PDFEngine._draw_wrapped_text(c, val, bx_right + lw, by_right, "Helvetica", 9, inner_right - (bx_right + lw) - 10, 11)
            by_right = next_y - 2 if next_y < by_right else by_right - 14

        sl(); c.line(inner_left, bankb, inner_right, bankb)

        # ================================================================
        # SECTION 7: TERMS & CONDITION
        # ================================================================
        term_lines = [("Helvetica-Bold", 10, "Terms & Conditions:")]
        terms = [
            "1. All disputes shall be settled in Katni court jurisdiction.",
            "2. Payments if NOT made within 7 days will attract 24% interest per month.",
            "3. Goods sold at buyer's risk after leaving our premises.",
            "4. We hereby declare that the goods mentioned in this bill are in the same quality and quantity which the buyer had agreed to purchase.",
            "5. Above mentioned goods are not to be consumed directly by the human.",
            "6. The goods covered under this invoice are unregistered trademarks and are non-branded goods.",
            "7. The above mentioned goods qualify for GST exemption (0% - Nil Slab) under HSN Codes 0713 (Pulses) and 2302 (Cattlefeed).",
        ]
        for t in terms:
            lines = PDFEngine._split_text(c, t, "Helvetica", 9, inner_w - 20)
            for l in lines:
                term_lines.append(("Helvetica", 9, l))
        
        terms_h = len(term_lines) * 13 + 10
        termt = bankb
        termb = termt - terms_h
        
        ty2 = termt - 14
        for font, size, txt in term_lines:
            c.setFont(font, size)
            c.setFillColor(PDFEngine.ACCENT_COLOR if font == "Helvetica-Bold" else colors.black)
            c.drawString(inner_left + 10, ty2, txt)
            ty2 -= 13
            
        sl(); c.line(inner_left, termb, inner_right, termb)

        # ================================================================
        # SECTION 8: SIGNATURE FOOTER & BORDER
        # ================================================================
        sig_base = termb - 35 
        
        c.setFont("Helvetica-Bold", 9); c.setFillColor(PDFEngine.ACCENT_COLOR)
        c.drawString(inner_left + 10, sig_base + 13, "Enclosed (1) ")
        ew = c.stringWidth("Enclosed (1) ", "Helvetica-Bold", 9)
        c.setFont("Helvetica", 9); c.setFillColor(colors.black)
        c.drawString(inner_left + 10 + ew, sig_base + 13, "Insurance Copy")

        c.setFont("Helvetica-Bold", 9); c.setFillColor(PDFEngine.ACCENT_COLOR)
        c.drawString(inner_left + 10, sig_base, "Enclosed (2) ")
        c.setFont("Helvetica", 9); c.setFillColor(colors.black)
        c.drawString(inner_left + 10 + ew, sig_base, "Mandi Anugya")

        fd2 = firm_config.get('firm_name', 'COMPANY').upper()
        c.setFont("Helvetica-Bold", 10); c.setFillColor(PDFEngine.ACCENT_COLOR)
        c.drawRightString(inner_right - 10, sig_base + 13, f"For {fd2}")
        c.setFont("Helvetica", 10); c.setFillColor(colors.black)
        c.drawRightString(inner_right - 10, sig_base, "Partner / Attorney")

        final_bottom = sig_base - 10
        sl(); c.rect(inner_left, final_bottom, inner_w, inner_top - final_bottom)

        c.save()
        return output_path