import datetime
import re
from decimal import Decimal
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from consultations.models import (
    Appointment,
    DemoPaymentDetail,
    Doctor,
    Patient,
    Payment,
    Prescription,
    PrescriptionItem,
    Review,
)
from consultations.utils_additions import format_dd_mm_yyyy


class TelemedicineAdditionsTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_user = User.objects.create_superuser(
            username="admin_test",
            email="admin@example.com",
            password="SafeTestPassword!1",
            first_name="Admin",
            last_name="One",
        )
        cls.doc1_user = User.objects.create_user(
            username="doc1_test",
            email="doc1@example.com",
            password="SafeTestPassword!1",
            first_name="Maya",
            last_name="Rao",
        )
        cls.doc2_user = User.objects.create_user(
            username="doc2_test",
            email="doc2@example.com",
            password="SafeTestPassword!1",
            first_name="Arjun",
            last_name="Nair",
        )
        cls.pat1_user = User.objects.create_user(
            username="pat1_test",
            email="pat1@example.com",
            password="SafeTestPassword!1",
            first_name="Priya",
            last_name="Menon",
        )
        cls.pat2_user = User.objects.create_user(
            username="pat2_test",
            email="pat2@example.com",
            password="SafeTestPassword!1",
            first_name="Karan",
            last_name="Shah",
        )
        cls.plain_user = User.objects.create_user(
            username="plain_test",
            email="plain@example.com",
            password="SafeTestPassword!1",
        )

        cls.doc1 = Doctor.objects.create(
            user=cls.doc1_user,
            specialization="Cardiology",
            qualification="MD",
            experience=10,
            consultation_fee=Decimal("650.00"),
            is_available=True,
        )
        cls.doc2 = Doctor.objects.create(
            user=cls.doc2_user,
            specialization="Dermatology",
            qualification="MBBS, MD",
            experience=7,
            consultation_fee=Decimal("450.00"),
            is_available=True,
        )
        cls.pat1 = Patient.objects.create(
            user=cls.pat1_user,
            date_of_birth=datetime.date(1995, 4, 12),
            gender="Female",
            blood_group="O+",
            address="12 MG Road, Bengaluru",
            phone="9876543210",
            emergency_contact="9876543211",
            medical_history="None",
        )
        cls.pat2 = Patient.objects.create(
            user=cls.pat2_user,
            date_of_birth=datetime.date(1990, 9, 25),
            gender="Male",
            blood_group="A+",
            address="45 Anna Salai, Chennai",
            phone="9123456780",
            emergency_contact="9123456781",
        )

        cls.appt1 = Appointment.objects.create(
            patient=cls.pat1,
            doctor=cls.doc1,
            appointment_date=datetime.date(2026, 12, 28),
            appointment_time=datetime.time(10, 30),
            mode="video",
            status="scheduled",
            symptoms="Follow-up consultation",
            meeting_link="https://meet.google.com/abc-defg-hij",
        )
        cls.appt2 = Appointment.objects.create(
            patient=cls.pat2,
            doctor=cls.doc2,
            appointment_date=datetime.date(2026, 12, 29),
            appointment_time=datetime.time(15, 0),
            mode="video",
            status="completed",
            symptoms="Skin rash",
        )
        cls.rx1 = Prescription.objects.create(
            appointment=cls.appt1,
            patient=cls.pat1,
            doctor=cls.doc1,
            notes="Rest and hydrate",
        )
        PrescriptionItem.objects.create(
            prescription=cls.rx1,
            medicine_name="Paracetamol",
            dosage="500 mg",
            frequency="Twice daily",
            duration="3 days",
        )

    def _assert_no_secrets_leaked(self, response_text):
        self.assertNotIn(settings.SECRET_KEY, response_text)
        self.assertNotIn("pbkdf2_sha256$", response_text)
        self.assertNotIn("SafeTestPassword!1", response_text)

    # ------------------------------------------------------------------
    # 1. Patient Profile tests
    # ------------------------------------------------------------------
    def test_patient_profile_requires_login(self):
        resp = self.client.get(reverse("consultations:patient_own_profile"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp["Location"])

        resp2 = self.client.get(
            reverse("consultations:patient_profile_detail", args=[self.pat1.pk])
        )
        self.assertEqual(resp2.status_code, 302)

    def test_patient_can_view_and_update_own_profile(self):
        self.client.force_login(self.pat1_user)
        url = reverse("consultations:patient_own_profile")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        body = resp.content.decode()
        self.assertContains(resp, "Priya Menon")
        self.assertContains(resp, "12-04-1995")
        self.assertContains(resp, "Save Profile")
        self._assert_no_secrets_leaked(body)

        post_resp = self.client.post(
            url,
            {
                "full_name": "Priya K Menon",
                "phone": "9000011111",
                "address": "88 Indiranagar, Bengaluru",
                "emergency_contact": "9000022222",
            },
            follow=True,
        )
        self.assertEqual(post_resp.status_code, 200)
        self.assertContains(post_resp, "Your profile has been updated successfully.")

        self.pat1.refresh_from_db()
        self.pat1_user.refresh_from_db()
        self.assertEqual(self.pat1_user.first_name, "Priya")
        self.assertEqual(self.pat1_user.last_name, "K Menon")
        self.assertEqual(self.pat1.phone, "9000011111")
        self.assertEqual(self.pat1.address, "88 Indiranagar, Bengaluru")
        self.assertEqual(self.pat1.emergency_contact, "9000022222")

    def test_patient_profile_validation_rejects_invalid_phone(self):
        self.client.force_login(self.pat1_user)
        resp = self.client.post(
            reverse("consultations:patient_own_profile"),
            {
                "full_name": "Priya Menon",
                "phone": "abc!!",
                "address": "Valid Address",
                "emergency_contact": "9000022222",
            },
        )
        self.assertEqual(resp.status_code, 400)
        self.assertContains(resp, "valid phone number", status_code=400)

    def test_patient_profile_rbac_strict_403(self):
        pat1_url = reverse("consultations:patient_profile_detail", args=[self.pat1.pk])
        pat2_url = reverse("consultations:patient_profile_detail", args=[self.pat2.pk])
        own_url = reverse("consultations:patient_own_profile")

        # Patient 1 can access own detail URL and cannot access Patient 2
        self.client.force_login(self.pat1_user)
        self.assertEqual(self.client.get(pat1_url).status_code, 200)
        self.assertEqual(self.client.get(pat2_url).status_code, 403)
        self.assertEqual(
            self.client.post(
                pat2_url,
                {
                    "full_name": "Hack",
                    "phone": "9999999999",
                    "address": "Hack",
                    "emergency_contact": "9999999998",
                },
            ).status_code,
            403,
        )

        # Assigned doctor gets read-only 200 on pat1, 403 on POST, 403 on pat2, 403 on /patient/profile/
        self.client.force_login(self.doc1_user)
        doc_resp = self.client.get(pat1_url)
        self.assertEqual(doc_resp.status_code, 200)
        self.assertContains(doc_resp, "Read-Only Access")
        self.assertNotContains(doc_resp, "Save Profile")
        self.assertEqual(
            self.client.post(
                pat1_url,
                {
                    "full_name": "Changed",
                    "phone": "9999999999",
                    "address": "Changed",
                    "emergency_contact": "9999999998",
                },
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get(pat2_url).status_code, 403)
        self.assertEqual(self.client.get(own_url).status_code, 403)

        # Admin gets read-only 200 on pat1 & pat2, 403 on POST, 403 on /patient/profile/
        self.client.force_login(self.admin_user)
        admin_resp = self.client.get(pat1_url)
        self.assertEqual(admin_resp.status_code, 200)
        self.assertContains(admin_resp, "Read-Only Access")
        self.assertNotContains(admin_resp, "Save Profile")
        self.assertEqual(
            self.client.post(pat1_url, {"full_name": "No"}).status_code,
            403,
        )
        self.assertEqual(self.client.get(own_url).status_code, 403)

        # Plain user gets 403 everywhere
        self.client.force_login(self.plain_user)
        self.assertEqual(self.client.get(pat1_url).status_code, 403)
        self.assertEqual(self.client.get(own_url).status_code, 403)

    # ------------------------------------------------------------------
    # 2. Demo Payment Checkout tests
    # ------------------------------------------------------------------
    def test_checkout_ui_no_manual_payment_id_and_has_all_methods(self):
        self.client.force_login(self.pat1_user)
        resp = self.client.get(
            reverse("consultations:demo_payment_checkout", args=[self.appt1.pk])
        )
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        self.assertNotIn("Demo / Simulation Mode - No Real Charge", html)
        self.assertNotIn("SIMULATION", html)
        self.assertNotIn("DEMO QR", html)
        self.assertNotIn("Simulated Demo Card", html)
        self.assertNotIn("Mock Card", html)
        self.assertNotIn("Pay Now (Demo)", html)
        self.assertIn("Select Payment Method", html)
        self.assertIn(f"#{self.appt1.pk}", html)
        self.assertIn("Dr. Maya Rao", html)
        self.assertIn("Priya Menon", html)
        self.assertIn("650.00", html)
        self.assertIn("28-12-2026", html)
        for label in ("GPay", "PhonePe", "Paytm", "UPI ID / QR", "Card", "NetBanking"):
            self.assertIn(label, html)
        # Ensure no manual Payment ID / Transaction ID input exists
        self.assertIsNone(re.search(r'name=["\']payment_id["\']', html))
        self.assertIsNone(re.search(r'name=["\']transaction_id["\']', html))
        self.assertIn("<svg", html)  # Local inline demo QR SVG
        self.assertNotIn(">DEMO<", html)
        self._assert_no_secrets_leaked(html)

        # Also verify /demo-pay/ list hides visible DEMO banner/text
        sel_resp = self.client.get(reverse("consultations:demo_payment_select"))
        self.assertEqual(sel_resp.status_code, 200)
        sel_html = sel_resp.content.decode()
        self.assertNotIn("Demo / Simulation Mode - No Real Charge", sel_html)
        self.assertNotIn("simulated checkout", sel_html.lower())
        self.assertNotIn(">DEMO<", sel_html)
        self.assertIn("Pay Now", sel_html)

    def test_checkout_rbac_blocks_unauthorized_users(self):
        checkout_url = reverse("consultations:demo_payment_checkout", args=[self.appt1.pk])
        select_url = reverse("consultations:demo_payment_select")

        for user in (self.pat2_user, self.doc1_user, self.admin_user, self.plain_user):
            self.client.force_login(user)
            self.assertEqual(self.client.get(checkout_url).status_code, 403)
            self.assertEqual(
                self.client.post(checkout_url, {"method": "gpay"}).status_code,
                403,
            )

        for user in (self.doc1_user, self.admin_user, self.plain_user):
            self.client.force_login(user)
            self.assertEqual(self.client.get(select_url).status_code, 403)

    def test_checkout_creates_unique_ref_ignores_tampered_fields_and_prevents_duplicates(self):
        self.client.force_login(self.pat1_user)
        checkout_url = reverse("consultations:demo_payment_checkout", args=[self.appt1.pk])
        receipt_url = reverse("consultations:demo_payment_receipt", args=[self.appt1.pk])

        # Tamper attempt: supply manual payment_id and amount=1.00
        resp = self.client.post(
            checkout_url,
            {
                "method": "gpay",
                "demo_upi_handle": "priya.demo@okaxis",
                "payment_id": "FAKE-MANUAL-ID",
                "amount": "1.00",
            },
        )
        self.assertRedirects(resp, receipt_url)

        payments = Payment.objects.filter(appointment=self.appt1, status="completed")
        self.assertEqual(payments.count(), 1)
        payment = payments.first()
        self.assertTrue(payment.payment_id.startswith("DEMO-GPAY-"))
        self.assertNotEqual(payment.payment_id, "FAKE-MANUAL-ID")
        self.assertEqual(payment.amount, Decimal("650.00"))
        detail = DemoPaymentDetail.objects.get(payment=payment)
        self.assertEqual(detail.method, "gpay")
        self.assertTrue(detail.is_demo)
        self.assertEqual(detail.paid_detail, "pr***@okaxis")

        # Duplicate POST must not create a second payment row
        dup_resp = self.client.post(checkout_url, {"method": "phonepe"})
        self.assertRedirects(dup_resp, receipt_url)
        self.assertEqual(
            Payment.objects.filter(appointment=self.appt1, status="completed").count(),
            1,
        )

        # GET on paid checkout redirects cleanly to receipt
        get_paid = self.client.get(checkout_url)
        self.assertRedirects(get_paid, receipt_url)

    def test_card_and_upi_hygiene(self):
        self.client.force_login(self.pat2_user)
        checkout_url = reverse("consultations:demo_payment_checkout", args=[self.appt2.pk])

        # Reject 16-digit card-like strings in demo_upi_handle
        bad_resp = self.client.post(
            checkout_url,
            {"method": "upi_qr", "demo_upi_handle": "4111 1111 1111 1111"},
        )
        self.assertEqual(bad_resp.status_code, 400)

        # Card method stores strictly masked static placeholder
        ok_resp = self.client.post(checkout_url, {"method": "card"})
        self.assertEqual(ok_resp.status_code, 302)
        detail = DemoPaymentDetail.objects.get(appointment=self.appt2)
        self.assertTrue(detail.reference_id.startswith("DEMO-CARD-"))
        self.assertEqual(detail.paid_detail, "Demo Card (•••• 4242)")

    def test_reference_id_collision_retries_inside_atomic(self):
        self.client.force_login(self.pat2_user)
        # Pre-seed a conflicting payment ID on appt1
        Payment.objects.create(
            appointment=self.appt1,
            patient=self.pat1,
            amount=Decimal("650.00"),
            payment_id="DEMO-PAYTM-COLLIDE",
            status="failed",
        )
        with patch(
            "consultations.views_additions.generate_demo_reference_id",
            side_effect=["DEMO-PAYTM-COLLIDE", "DEMO-PAYTM-UNIQUE-OK"],
        ):
            resp = self.client.post(
                reverse("consultations:demo_payment_checkout", args=[self.appt2.pk]),
                {"method": "paytm"},
            )
        self.assertEqual(resp.status_code, 302)
        p = Payment.objects.get(appointment=self.appt2, status="completed")
        self.assertEqual(p.payment_id, "DEMO-PAYTM-UNIQUE-OK")

    def test_all_six_demo_methods_supported(self):
        methods = ["gpay", "phonepe", "paytm", "upi_qr", "card", "netbanking"]
        expected_prefixes = {
            "gpay": "DEMO-GPAY-",
            "phonepe": "DEMO-PHONEPE-",
            "paytm": "DEMO-PAYTM-",
            "upi_qr": "DEMO-UPIQR-",
            "card": "DEMO-CARD-",
            "netbanking": "DEMO-NETBANK-",
        }
        self.client.force_login(self.pat1_user)
        for idx, method in enumerate(methods):
            appt = Appointment.objects.create(
                patient=self.pat1,
                doctor=self.doc1,
                appointment_date=datetime.date(2026, 12, 10 + idx),
                appointment_time=datetime.time(9, 0),
                mode="video",
                status="scheduled",
                symptoms=f"Test {method}",
            )
            payload = {"method": method}
            if method == "netbanking":
                payload["demo_bank"] = "Demo State Bank"
            resp = self.client.post(
                reverse("consultations:demo_payment_checkout", args=[appt.pk]),
                payload,
            )
            self.assertEqual(resp.status_code, 302)
            detail = DemoPaymentDetail.objects.get(appointment=appt)
            self.assertTrue(detail.reference_id.startswith(expected_prefixes[method]))
            self.assertEqual(detail.method, method)

    # ------------------------------------------------------------------
    # 3. Doctor Live Status & Records + 4. Receipts & Post-Payment Link
    # ------------------------------------------------------------------
    def test_doctor_live_status_records_receipt_and_txt_download(self):
        # Patient 1 completes demo payment for appt1
        self.client.force_login(self.pat1_user)
        self.client.post(
            reverse("consultations:demo_payment_checkout", args=[self.appt1.pk]),
            {"method": "phonepe"},
        )
        payment = Payment.objects.get(appointment=self.appt1, status="completed")
        today_ddmmyyyy = format_dd_mm_yyyy(timezone.now())

        # Patient receipt page: DD-MM-YYYY, window.print(), .txt link, small Leave a Review link, NO embedded form
        receipt_url = reverse("consultations:demo_payment_receipt", args=[self.appt1.pk])
        r_resp = self.client.get(receipt_url)
        self.assertEqual(r_resp.status_code, 200)
        r_html = r_resp.content.decode()
        self.assertIn("Paid / Received", r_html)
        self.assertNotIn("Demo / Simulation Mode - No Real Charge", r_html)
        self.assertNotIn("Simulation Notice", r_html)
        self.assertIn("PhonePe", r_html)
        self.assertIn(payment.payment_id, r_html)
        self.assertIn(today_ddmmyyyy, r_html)
        self.assertIn("28-12-2026", r_html)
        self.assertIn("window.print()", r_html)
        self.assertIn(f"/appointments/{self.appt1.pk}/demo-pay/receipt.txt", r_html)
        self.assertIn("Leave a Review", r_html)
        # Ensure NO embedded review form on receipt page
        self.assertNotIn("name=\"rating\"", r_html)
        self.assertNotIn("Submit Review", r_html)
        self._assert_no_secrets_leaked(r_html)

        # Server-side .txt download
        txt_url = reverse("consultations:demo_payment_receipt_txt", args=[self.appt1.pk])
        t_resp = self.client.get(txt_url)
        self.assertEqual(t_resp.status_code, 200)
        self.assertEqual(t_resp["Content-Type"], "text/plain; charset=utf-8")
        self.assertIn(
            f'filename="receipt-appointment-{self.appt1.pk}.txt"',
            t_resp["Content-Disposition"],
        )
        self.assertEqual(t_resp["X-Content-Type-Options"], "nosniff")
        t_body = t_resp.content.decode()
        self.assertIn("Demo / Simulation Mode - No Real Charge", t_body)
        self.assertIn("Paid / Received", t_body)
        self.assertIn("PhonePe", t_body)
        self.assertIn(payment.payment_id, t_body)
        self.assertIn(today_ddmmyyyy, t_body)
        self.assertIn("28-12-2026", t_body)
        self.assertIn("INR 650.00", t_body)
        self._assert_no_secrets_leaked(t_body)

        # Doctor 1 Dashboard, Prescriptions, and Records reflect live Paid status from MySQL
        self.client.force_login(self.doc1_user)
        for view_url in (
            reverse("consultations:dashboard"),
            reverse("consultations:prescriptions"),
            reverse("consultations:doctor_records"),
            reverse("consultations:prescription_detail", args=[self.rx1.pk]),
        ):
            v_resp = self.client.get(view_url)
            self.assertEqual(v_resp.status_code, 200, f"Failed on {view_url}")
            self.assertContains(v_resp, "Paid / Received")
            self.assertContains(v_resp, "PhonePe")
            self.assertContains(v_resp, today_ddmmyyyy)

        # Doctor 1 can view/download receipt (and does NOT see Leave a Review)
        doc_receipt = self.client.get(receipt_url)
        self.assertEqual(doc_receipt.status_code, 200)
        self.assertNotContains(doc_receipt, "Leave a Review")
        self.assertEqual(self.client.get(txt_url).status_code, 200)

        # Doctor 1 Records scopes strictly to Doctor 1's patients (not pat2)
        records_resp = self.client.get(reverse("consultations:doctor_records"))
        self.assertNotContains(records_resp, "Karan Shah")

        # Filter paid / pending
        self.assertContains(
            self.client.get(reverse("consultations:doctor_records") + "?status=paid"),
            payment.payment_id,
        )
        self.assertNotContains(
            self.client.get(reverse("consultations:doctor_records") + "?status=pending"),
            payment.payment_id,
        )

        # RBAC: Doctor 2, Patient 2, Plain user get 403 on appt1 receipt & .txt
        for user in (self.doc2_user, self.pat2_user, self.plain_user):
            self.client.force_login(user)
            self.assertEqual(self.client.get(receipt_url).status_code, 403)
            self.assertEqual(self.client.get(txt_url).status_code, 403)

        # RBAC: Patient 1, Patient 2, Plain user get 403 on /doctor/records/
        for user in (self.pat1_user, self.pat2_user, self.plain_user):
            self.client.force_login(user)
            self.assertEqual(
                self.client.get(reverse("consultations:doctor_records")).status_code,
                403,
            )

        # Admin sees appt1 paid & total revenue updated
        self.client.force_login(self.admin_user)
        admin_records = self.client.get(reverse("consultations:doctor_records"))
        self.assertEqual(admin_records.status_code, 200)
        self.assertContains(admin_records, "Paid / Received")
        self.assertContains(admin_records, "Karan Shah")
        self.assertEqual(self.client.get(receipt_url).status_code, 200)
        self.assertEqual(self.client.get(txt_url).status_code, 200)

        # After patient submits review, receipt hides "Leave a Review" link
        Review.objects.create(
            appointment=self.appt1,
            patient=self.pat1,
            doctor=self.doc1,
            rating=5,
            comment="Great doctor",
        )
        self.client.force_login(self.pat1_user)
        after_review = self.client.get(receipt_url)
        self.assertNotContains(after_review, "Leave a Review")
        self.assertContains(after_review, "Review submitted")

    def test_unpaid_receipt_returns_404_for_authorized_403_for_others(self):
        receipt_url = reverse("consultations:demo_payment_receipt", args=[self.appt2.pk])
        txt_url = reverse("consultations:demo_payment_receipt_txt", args=[self.appt2.pk])

        self.client.force_login(self.pat2_user)
        self.assertEqual(self.client.get(receipt_url).status_code, 404)
        self.assertEqual(self.client.get(txt_url).status_code, 404)

        self.client.force_login(self.doc1_user)
        self.assertEqual(self.client.get(receipt_url).status_code, 403)
        self.assertEqual(self.client.get(txt_url).status_code, 403)

    # ------------------------------------------------------------------
    # 5. Existing feature regression & target="_blank" checks
    # ------------------------------------------------------------------
    def test_existing_routes_and_target_blank_preserved(self):
        # Guest routes
        for url in (
            reverse("consultations:home"),
            reverse("consultations:doctors"),
            reverse("consultations:doctor_detail", args=[self.doc1.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 200)

        # Patient routes + target="_blank" on Make Payment
        self.client.force_login(self.pat1_user)
        dash = self.client.get(reverse("consultations:dashboard"))
        self.assertEqual(dash.status_code, 200)
        dash_html = dash.content.decode()
        self.assertIn('target="_blank"', dash_html)
        self.assertIn("/demo-pay/", dash_html)
        self.assertIn("/patient/profile/", dash_html)
        for url in (
            reverse("consultations:messages"),
            reverse("consultations:add_health_metric"),
            reverse("consultations:add_review"),
            reverse("consultations:prescription_detail", args=[self.rx1.pk]),
            reverse("consultations:video_call", args=[self.appt1.pk]),
            reverse("consultations:payment_create"),
        ):
            self.assertEqual(self.client.get(url).status_code, 200, f"Patient failed on {url}")

        # Admin analytics route
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(reverse("consultations:analytics")).status_code, 200)

    def test_dual_role_doctor_admin_renders_doctor_first_with_admin_button(self):
        # Mirror elcot: superuser + staff + linked Doctor profile
        dual_user = User.objects.create_superuser(
            username="dual_elcot",
            email="dual@example.com",
            password="SafeTestPassword!1",
            first_name="Elcot",
            last_name="Doc",
        )
        dual_doc = Doctor.objects.create(
            user=dual_user,
            specialization="General Medicine",
            qualification="MBBS",
            experience=8,
            consultation_fee=Decimal("500.00"),
            is_available=True,
        )
        own_appt = Appointment.objects.create(
            patient=self.pat1,
            doctor=dual_doc,
            appointment_date=datetime.date(2026, 12, 30),
            appointment_time=datetime.time(11, 0),
            mode="video",
            status="scheduled",
            symptoms="Dual role checkup",
        )
        Prescription.objects.create(
            appointment=own_appt,
            patient=self.pat1,
            doctor=dual_doc,
            notes="Own dual rx",
        )

        self.client.force_login(dual_user)

        # /prescriptions/: Doctor badge + separate Admin button + own-record scoping
        rx_resp = self.client.get(reverse("consultations:prescriptions"))
        self.assertEqual(rx_resp.status_code, 200)
        rx_html = rx_resp.content.decode()
        self.assertIn('<span class="badge bg-info text-dark ms-1">Doctor</span>', rx_html)
        self.assertNotIn('<span class="badge bg-warning text-dark ms-1">Admin</span>', rx_html)
        self.assertIn('href="/admin/">Admin</a>', rx_html)
        self.assertNotIn("All prescriptions across doctors (Admin access)", rx_html)
        self.assertIn("Manage prescriptions for your assigned appointments", rx_html)
        self.assertIn(f"#{own_appt.pk}", rx_html)
        self.assertNotIn("Karan Shah", rx_html)

        # /dashboard/: Doctor Dashboard (not Admin Dashboard), own records only
        dash_resp = self.client.get(reverse("consultations:dashboard"))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, "Doctor Dashboard")
        self.assertNotContains(dash_resp, "Admin Dashboard")
        self.assertNotContains(dash_resp, "Karan Shah")
        self.assertContains(dash_resp, 'href="/admin/">Admin</a>')

        # /doctor/records/: own records only, no cross-doctor dump
        rec_resp = self.client.get(reverse("consultations:doctor_records"))
        self.assertEqual(rec_resp.status_code, 200)
        self.assertNotContains(rec_resp, "All platform appointment billing records")
        self.assertNotContains(rec_resp, "Karan Shah")

        # /prescriptions/create/: dropdown scoped to own appointments only
        create_resp = self.client.get(reverse("consultations:prescription_create"))
        self.assertEqual(create_resp.status_code, 200)
        self.assertContains(create_resp, f"#{own_appt.pk}")
        self.assertNotContains(create_resp, f"#{self.appt2.pk}")

        # /analytics/ remains accessible (no loss of admin capabilities)
        self.assertEqual(self.client.get(reverse("consultations:analytics")).status_code, 200)
