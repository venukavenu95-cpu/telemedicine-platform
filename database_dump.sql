CREATE DATABASE  IF NOT EXISTS `telemedicine_db` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;
USE `telemedicine_db`;
-- MySQL dump 10.13  Distrib 8.0.46, for Win64 (x86_64)
--
-- Host: localhost    Database: telemedicine_db
-- ------------------------------------------------------
-- Server version	8.0.46

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `auth_group`
--

DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group`
--

LOCK TABLES `auth_group` WRITE;
/*!40000 ALTER TABLE `auth_group` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_group_permissions`
--

DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `group_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group_permissions`
--

LOCK TABLES `auth_group_permissions` WRITE;
/*!40000 ALTER TABLE `auth_group_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=65 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_permission`
--

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',2,'add_permission'),(6,'Can change permission',2,'change_permission'),(7,'Can delete permission',2,'delete_permission'),(8,'Can view permission',2,'view_permission'),(9,'Can add group',3,'add_group'),(10,'Can change group',3,'change_group'),(11,'Can delete group',3,'delete_group'),(12,'Can view group',3,'view_group'),(13,'Can add user',4,'add_user'),(14,'Can change user',4,'change_user'),(15,'Can delete user',4,'delete_user'),(16,'Can view user',4,'view_user'),(17,'Can add content type',5,'add_contenttype'),(18,'Can change content type',5,'change_contenttype'),(19,'Can delete content type',5,'delete_contenttype'),(20,'Can view content type',5,'view_contenttype'),(21,'Can add session',6,'add_session'),(22,'Can change session',6,'change_session'),(23,'Can delete session',6,'delete_session'),(24,'Can view session',6,'view_session'),(25,'Can add prescription item',7,'add_prescriptionitem'),(26,'Can change prescription item',7,'change_prescriptionitem'),(27,'Can delete prescription item',7,'delete_prescriptionitem'),(28,'Can view prescription item',7,'view_prescriptionitem'),(29,'Can add doctor',8,'add_doctor'),(30,'Can change doctor',8,'change_doctor'),(31,'Can delete doctor',8,'delete_doctor'),(32,'Can view doctor',8,'view_doctor'),(33,'Can add message',9,'add_message'),(34,'Can change message',9,'change_message'),(35,'Can delete message',9,'delete_message'),(36,'Can view message',9,'view_message'),(37,'Can add availability',10,'add_availability'),(38,'Can change availability',10,'change_availability'),(39,'Can delete availability',10,'delete_availability'),(40,'Can view availability',10,'view_availability'),(41,'Can add patient',11,'add_patient'),(42,'Can change patient',11,'change_patient'),(43,'Can delete patient',11,'delete_patient'),(44,'Can view patient',11,'view_patient'),(45,'Can add review',12,'add_review'),(46,'Can change review',12,'change_review'),(47,'Can delete review',12,'delete_review'),(48,'Can view review',12,'view_review'),(49,'Can add health metric',13,'add_healthmetric'),(50,'Can change health metric',13,'change_healthmetric'),(51,'Can delete health metric',13,'delete_healthmetric'),(52,'Can view health metric',13,'view_healthmetric'),(53,'Can add payment',14,'add_payment'),(54,'Can change payment',14,'change_payment'),(55,'Can delete payment',14,'delete_payment'),(56,'Can view payment',14,'view_payment'),(57,'Can add appointment',15,'add_appointment'),(58,'Can change appointment',15,'change_appointment'),(59,'Can delete appointment',15,'delete_appointment'),(60,'Can view appointment',15,'view_appointment'),(61,'Can add prescription',16,'add_prescription'),(62,'Can change prescription',16,'change_prescription'),(63,'Can delete prescription',16,'delete_prescription'),(64,'Can view prescription',16,'view_prescription');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user`
--

DROP TABLE IF EXISTS `auth_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user`
--

LOCK TABLES `auth_user` WRITE;
/*!40000 ALTER TABLE `auth_user` DISABLE KEYS */;
INSERT INTO `auth_user` VALUES (1,'pbkdf2_sha256$870000$1BhFZi5gEO4ZbgHY50QeLj$G0hmBw5fPRo1NtiW8jHoCBzW2Thu9DJnEJ/jZqLr+Dc=','2026-12-18 10:08:24.684061',1,'elcot','','','',1,1,'2026-12-18 10:04:39.705538'),(2,'pbkdf2_sha256$1000000$pbUJv2VJn5FEoyMYLJTpjq$C7pnWvWgXHTd6awhDXrPc01wK0LM7WIEil//h6P9lYw=',NULL,0,'patient1','','','',0,1,'2026-12-19 05:23:33.990642');
/*!40000 ALTER TABLE `auth_user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user_groups`
--

DROP TABLE IF EXISTS `auth_user_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_groups` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `group_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`),
  CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user_groups`
--

LOCK TABLES `auth_user_groups` WRITE;
/*!40000 ALTER TABLE `auth_user_groups` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_user_groups` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user_user_permissions`
--

DROP TABLE IF EXISTS `auth_user_user_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_user_permissions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user_user_permissions`
--

LOCK TABLES `auth_user_user_permissions` WRITE;
/*!40000 ALTER TABLE `auth_user_user_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_user_user_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_appointment`
--

DROP TABLE IF EXISTS `consultations_appointment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_appointment` (
  `id` int NOT NULL AUTO_INCREMENT,
  `appointment_date` date NOT NULL,
  `appointment_time` time(6) NOT NULL,
  `mode` varchar(20) NOT NULL,
  `status` varchar(20) NOT NULL,
  `symptoms` longtext NOT NULL,
  `diagnosis` longtext NOT NULL,
  `notes` longtext NOT NULL,
  `meeting_link` varchar(200) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `doctor_id` int NOT NULL,
  `patient_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `consultations_appoin_patient_id_1aef0d7e_fk_consultat` (`patient_id`),
  KEY `consultations_appoin_doctor_id_92626517_fk_consultat` (`doctor_id`),
  CONSTRAINT `consultations_appoin_doctor_id_92626517_fk_consultat` FOREIGN KEY (`doctor_id`) REFERENCES `consultations_doctor` (`id`),
  CONSTRAINT `consultations_appoin_patient_id_1aef0d7e_fk_consultat` FOREIGN KEY (`patient_id`) REFERENCES `consultations_patient` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_appointment`
--

LOCK TABLES `consultations_appointment` WRITE;
/*!40000 ALTER TABLE `consultations_appointment` DISABLE KEYS */;
INSERT INTO `consultations_appointment` VALUES (1,'2026-12-19','05:29:32.000000','video','scheduled','Fever and mild headache.','','','','2026-12-19 05:31:27.096050','2026-12-19 05:31:27.096094',1,1);
/*!40000 ALTER TABLE `consultations_appointment` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_availability`
--

DROP TABLE IF EXISTS `consultations_availability`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_availability` (
  `id` int NOT NULL AUTO_INCREMENT,
  `day` varchar(20) NOT NULL,
  `start_time` time(6) NOT NULL,
  `end_time` time(6) NOT NULL,
  `slot_duration` int NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `doctor_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `consultations_availa_doctor_id_8fc1d9b9_fk_consultat` (`doctor_id`),
  CONSTRAINT `consultations_availa_doctor_id_8fc1d9b9_fk_consultat` FOREIGN KEY (`doctor_id`) REFERENCES `consultations_doctor` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_availability`
--

LOCK TABLES `consultations_availability` WRITE;
/*!40000 ALTER TABLE `consultations_availability` DISABLE KEYS */;
/*!40000 ALTER TABLE `consultations_availability` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_doctor`
--

DROP TABLE IF EXISTS `consultations_doctor`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_doctor` (
  `id` int NOT NULL AUTO_INCREMENT,
  `specialization` varchar(100) NOT NULL,
  `qualification` varchar(200) NOT NULL,
  `experience` int NOT NULL,
  `consultation_fee` decimal(10,2) NOT NULL,
  `is_available` tinyint(1) NOT NULL,
  `bio` longtext NOT NULL,
  `profile_image` varchar(100) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `consultations_doctor_user_id_37280c59_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_doctor`
--

LOCK TABLES `consultations_doctor` WRITE;
/*!40000 ALTER TABLE `consultations_doctor` DISABLE KEYS */;
INSERT INTO `consultations_doctor` VALUES (1,'General Medicine','MBBS',5,500.00,1,'Experienced general physician for online consultations.','','2026-12-19 05:18:51.149163','2026-12-19 05:18:51.149195',1);
/*!40000 ALTER TABLE `consultations_doctor` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_healthmetric`
--

DROP TABLE IF EXISTS `consultations_healthmetric`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_healthmetric` (
  `id` int NOT NULL AUTO_INCREMENT,
  `blood_pressure_systolic` int DEFAULT NULL,
  `blood_pressure_diastolic` int DEFAULT NULL,
  `heart_rate` int DEFAULT NULL,
  `temperature` double DEFAULT NULL,
  `weight` double DEFAULT NULL,
  `blood_sugar` double DEFAULT NULL,
  `oxygen_level` int DEFAULT NULL,
  `recorded_date` datetime(6) NOT NULL,
  `notes` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `patient_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `consultations_health_patient_id_5fa08e55_fk_consultat` (`patient_id`),
  CONSTRAINT `consultations_health_patient_id_5fa08e55_fk_consultat` FOREIGN KEY (`patient_id`) REFERENCES `consultations_patient` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_healthmetric`
--

LOCK TABLES `consultations_healthmetric` WRITE;
/*!40000 ALTER TABLE `consultations_healthmetric` DISABLE KEYS */;
INSERT INTO `consultations_healthmetric` VALUES (1,120,80,76,98.6,60,98,98,'2026-12-19 06:10:39.000000','Normal baseline vitals recorded.','2026-12-19 06:12:43.080831',1);
/*!40000 ALTER TABLE `consultations_healthmetric` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_message`
--

DROP TABLE IF EXISTS `consultations_message`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_message` (
  `id` int NOT NULL AUTO_INCREMENT,
  `content` longtext NOT NULL,
  `is_read` tinyint(1) NOT NULL,
  `read_at` datetime(6) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `appointment_id` int DEFAULT NULL,
  `receiver_id` int NOT NULL,
  `sender_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `consultations_messag_appointment_id_18715b22_fk_consultat` (`appointment_id`),
  KEY `consultations_message_receiver_id_53f97606_fk_auth_user_id` (`receiver_id`),
  KEY `consultations_message_sender_id_5b03ec23_fk_auth_user_id` (`sender_id`),
  CONSTRAINT `consultations_messag_appointment_id_18715b22_fk_consultat` FOREIGN KEY (`appointment_id`) REFERENCES `consultations_appointment` (`id`),
  CONSTRAINT `consultations_message_receiver_id_53f97606_fk_auth_user_id` FOREIGN KEY (`receiver_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `consultations_message_sender_id_5b03ec23_fk_auth_user_id` FOREIGN KEY (`sender_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_message`
--

LOCK TABLES `consultations_message` WRITE;
/*!40000 ALTER TABLE `consultations_message` DISABLE KEYS */;
INSERT INTO `consultations_message` VALUES (1,'Hello Patient1',0,NULL,'2026-12-19 05:35:55.609183',1,2,1);
/*!40000 ALTER TABLE `consultations_message` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_patient`
--

DROP TABLE IF EXISTS `consultations_patient`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_patient` (
  `id` int NOT NULL AUTO_INCREMENT,
  `date_of_birth` date NOT NULL,
  `gender` varchar(10) NOT NULL,
  `blood_group` varchar(5) NOT NULL,
  `address` longtext NOT NULL,
  `phone` varchar(15) NOT NULL,
  `emergency_contact` varchar(15) NOT NULL,
  `medical_history` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `consultations_patient_user_id_a1fe783b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_patient`
--

LOCK TABLES `consultations_patient` WRITE;
/*!40000 ALTER TABLE `consultations_patient` DISABLE KEYS */;
INSERT INTO `consultations_patient` VALUES (1,'2000-01-01','Female','O+','Nagercoil, Kanyakumari, Tamil Nadu','9876543210','9876543211','No known allergies. Occasional seasonal fever.','2026-12-19 05:28:06.049780','2026-12-19 05:28:06.049814',2);
/*!40000 ALTER TABLE `consultations_patient` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_payment`
--

DROP TABLE IF EXISTS `consultations_payment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_payment` (
  `id` int NOT NULL AUTO_INCREMENT,
  `amount` decimal(10,2) NOT NULL,
  `payment_id` varchar(100) NOT NULL,
  `status` varchar(20) NOT NULL,
  `payment_date` datetime(6) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `appointment_id` int NOT NULL,
  `patient_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `payment_id` (`payment_id`),
  KEY `consultations_paymen_appointment_id_623b0173_fk_consultat` (`appointment_id`),
  KEY `consultations_paymen_patient_id_3359ea6a_fk_consultat` (`patient_id`),
  CONSTRAINT `consultations_paymen_appointment_id_623b0173_fk_consultat` FOREIGN KEY (`appointment_id`) REFERENCES `consultations_appointment` (`id`),
  CONSTRAINT `consultations_paymen_patient_id_3359ea6a_fk_consultat` FOREIGN KEY (`patient_id`) REFERENCES `consultations_patient` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_payment`
--

LOCK TABLES `consultations_payment` WRITE;
/*!40000 ALTER TABLE `consultations_payment` DISABLE KEYS */;
/*!40000 ALTER TABLE `consultations_payment` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_prescription`
--

DROP TABLE IF EXISTS `consultations_prescription`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_prescription` (
  `id` int NOT NULL AUTO_INCREMENT,
  `prescribed_date` date NOT NULL,
  `notes` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `appointment_id` int NOT NULL,
  `doctor_id` int NOT NULL,
  `patient_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `consultations_prescr_appointment_id_100b4d16_fk_consultat` (`appointment_id`),
  KEY `consultations_prescr_doctor_id_b074e124_fk_consultat` (`doctor_id`),
  KEY `consultations_prescr_patient_id_dd0d0cd5_fk_consultat` (`patient_id`),
  CONSTRAINT `consultations_prescr_appointment_id_100b4d16_fk_consultat` FOREIGN KEY (`appointment_id`) REFERENCES `consultations_appointment` (`id`),
  CONSTRAINT `consultations_prescr_doctor_id_b074e124_fk_consultat` FOREIGN KEY (`doctor_id`) REFERENCES `consultations_doctor` (`id`),
  CONSTRAINT `consultations_prescr_patient_id_dd0d0cd5_fk_consultat` FOREIGN KEY (`patient_id`) REFERENCES `consultations_patient` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_prescription`
--

LOCK TABLES `consultations_prescription` WRITE;
/*!40000 ALTER TABLE `consultations_prescription` DISABLE KEYS */;
INSERT INTO `consultations_prescription` VALUES (1,'2026-12-19','Mild fever. Take fluids and rest. Follow up if needed.','2026-12-19 06:08:19.510777','2026-12-19 06:08:19.510817',1,1,1);
/*!40000 ALTER TABLE `consultations_prescription` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_prescriptionitem`
--

DROP TABLE IF EXISTS `consultations_prescriptionitem`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_prescriptionitem` (
  `id` int NOT NULL AUTO_INCREMENT,
  `medicine_name` varchar(200) NOT NULL,
  `dosage` varchar(50) NOT NULL,
  `frequency` varchar(100) NOT NULL,
  `duration` varchar(50) NOT NULL,
  `instructions` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `prescription_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `consultations_prescr_prescription_id_ad06b8fb_fk_consultat` (`prescription_id`),
  CONSTRAINT `consultations_prescr_prescription_id_ad06b8fb_fk_consultat` FOREIGN KEY (`prescription_id`) REFERENCES `consultations_prescription` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_prescriptionitem`
--

LOCK TABLES `consultations_prescriptionitem` WRITE;
/*!40000 ALTER TABLE `consultations_prescriptionitem` DISABLE KEYS */;
INSERT INTO `consultations_prescriptionitem` VALUES (1,'Paracetamol 500mg','1 tablet','Twice daily','3 days','After meals with warm water.','2026-12-19 06:10:31.053085',1);
/*!40000 ALTER TABLE `consultations_prescriptionitem` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultations_review`
--

DROP TABLE IF EXISTS `consultations_review`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultations_review` (
  `id` int NOT NULL AUTO_INCREMENT,
  `rating` int NOT NULL,
  `comment` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `appointment_id` int NOT NULL,
  `doctor_id` int NOT NULL,
  `patient_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `appointment_id` (`appointment_id`),
  KEY `consultations_review_doctor_id_7ffedde8_fk_consultat` (`doctor_id`),
  KEY `consultations_review_patient_id_0e6df8dc_fk_consultat` (`patient_id`),
  CONSTRAINT `consultations_review_appointment_id_52399842_fk_consultat` FOREIGN KEY (`appointment_id`) REFERENCES `consultations_appointment` (`id`),
  CONSTRAINT `consultations_review_doctor_id_7ffedde8_fk_consultat` FOREIGN KEY (`doctor_id`) REFERENCES `consultations_doctor` (`id`),
  CONSTRAINT `consultations_review_patient_id_0e6df8dc_fk_consultat` FOREIGN KEY (`patient_id`) REFERENCES `consultations_patient` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultations_review`
--

LOCK TABLES `consultations_review` WRITE;
/*!40000 ALTER TABLE `consultations_review` DISABLE KEYS */;
/*!40000 ALTER TABLE `consultations_review` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_admin_log`
--

DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` int NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint unsigned NOT NULL,
  `change_message` longtext NOT NULL,
  `content_type_id` int DEFAULT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`),
  CONSTRAINT `django_admin_log_chk_1` CHECK ((`action_flag` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_admin_log`
--

LOCK TABLES `django_admin_log` WRITE;
/*!40000 ALTER TABLE `django_admin_log` DISABLE KEYS */;
INSERT INTO `django_admin_log` VALUES (1,'2026-12-19 05:18:51.154031','1','Dr. elcot',1,'[{\"added\": {}}]',8,1),(2,'2026-12-19 05:23:34.609599','2','patient1',1,'[{\"added\": {}}]',4,1),(3,'2026-12-19 05:28:06.052090','1','patient1',1,'[{\"added\": {}}]',11,1),(4,'2026-12-19 05:31:27.103089','1','patient1 - Dr. elcot - 2026-12-19',1,'[{\"added\": {}}]',15,1),(5,'2026-12-19 06:08:19.520120','1','Prescription - patient1 - 2026-12-19',1,'[{\"added\": {}}]',16,1),(6,'2026-12-19 06:10:31.059262','1','Paracetamol 500mg - 1 tablet',1,'[{\"added\": {}}]',7,1),(7,'2026-12-19 06:12:43.085897','1','patient1 - 2026-12-19 06:10:39+00:00',1,'[{\"added\": {}}]',13,1);
/*!40000 ALTER TABLE `django_admin_log` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_content_type`
--

DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_content_type`
--

LOCK TABLES `django_content_type` WRITE;
/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES (1,'admin','logentry'),(3,'auth','group'),(2,'auth','permission'),(4,'auth','user'),(15,'consultations','appointment'),(10,'consultations','availability'),(8,'consultations','doctor'),(13,'consultations','healthmetric'),(9,'consultations','message'),(11,'consultations','patient'),(14,'consultations','payment'),(16,'consultations','prescription'),(7,'consultations','prescriptionitem'),(12,'consultations','review'),(5,'contenttypes','contenttype'),(6,'sessions','session');
/*!40000 ALTER TABLE `django_content_type` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_migrations`
--

DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=20 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_migrations`
--

LOCK TABLES `django_migrations` WRITE;
/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES (1,'contenttypes','0001_initial','2026-12-18 09:59:17.170266'),(2,'auth','0001_initial','2026-12-18 09:59:18.272846'),(3,'admin','0001_initial','2026-12-18 09:59:18.504320'),(4,'admin','0002_logentry_remove_auto_add','2026-12-18 09:59:18.514708'),(5,'admin','0003_logentry_add_action_flag_choices','2026-12-18 09:59:18.526569'),(6,'contenttypes','0002_remove_content_type_name','2026-12-18 09:59:18.698341'),(7,'auth','0002_alter_permission_name_max_length','2026-12-18 09:59:18.798071'),(8,'auth','0003_alter_user_email_max_length','2026-12-18 09:59:18.828736'),(9,'auth','0004_alter_user_username_opts','2026-12-18 09:59:18.838728'),(10,'auth','0005_alter_user_last_login_null','2026-12-18 09:59:18.931380'),(11,'auth','0006_require_contenttypes_0002','2026-12-18 09:59:18.935822'),(12,'auth','0007_alter_validators_add_error_messages','2026-12-18 09:59:18.947234'),(13,'auth','0008_alter_user_username_max_length','2026-12-18 09:59:19.056932'),(14,'auth','0009_alter_user_last_name_max_length','2026-12-18 09:59:19.172608'),(15,'auth','0010_alter_group_name_max_length','2026-12-18 09:59:19.204058'),(16,'auth','0011_update_proxy_permissions','2026-12-18 09:59:19.213484'),(17,'auth','0012_alter_user_first_name_max_length','2026-12-18 09:59:19.325534'),(18,'sessions','0001_initial','2026-12-18 09:59:19.383868'),(19,'consultations','0001_initial','2026-12-18 10:38:23.652820');
/*!40000 ALTER TABLE `django_migrations` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_session`
--

DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_session`
--

LOCK TABLES `django_session` WRITE;
/*!40000 ALTER TABLE `django_session` DISABLE KEYS */;
INSERT INTO `django_session` VALUES ('xzfvpnmc2l9yu6pozqi0zhh65rxfeluz','.eJxVjMsOgjAQAP9lz6bpYl_L0TvfQLbb1qIGEgon478bEg56nZnMG0betzruLa_jlKAHhMsviyzPPB8iPXi-L0qWeVunqI5EnbapYUn5dTvbv0HlVqEHR856pISChM4aLVQoXD0RWl28CUWsJBfJG1eK4aBRd4E4W5ZO6wKfL6unNtM:1xeUsy:9UktywtYOmSa9d_XQhMk9CDaXbd-eLtPSDai7f_8aR8','2027-01-01 10:08:24.697121');
/*!40000 ALTER TABLE `django_session` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-19 13:41:48
