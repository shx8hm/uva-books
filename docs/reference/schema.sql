-- MySQL dump 10.13  Distrib 8.0.46, for Linux (x86_64)
--
-- Host: 127.0.0.1    Database: uvabook
-- ------------------------------------------------------
-- Server version	8.0.46-google

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `uvabook`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `uvabook` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

USE `uvabook`;

--
-- Table structure for table `Address`
--

DROP TABLE IF EXISTS `Address`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Address` (
  `address_id` int NOT NULL AUTO_INCREMENT,
  `address_line_1` varchar(255) NOT NULL,
  `address_line_2` varchar(255) NOT NULL DEFAULT '',
  `city` varchar(100) NOT NULL,
  `state` char(2) NOT NULL,
  `zip` varchar(10) NOT NULL,
  `country` char(3) NOT NULL,
  PRIMARY KEY (`address_id`),
  UNIQUE KEY `unique_full_address` (`address_line_1`,`address_line_2`,`city`,`state`,`zip`,`country`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Address`
--

LOCK TABLES `Address` WRITE;
/*!40000 ALTER TABLE `Address` DISABLE KEYS */;
INSERT INTO `Address` VALUES (1,'1215 Lee St','Apt 4B','Charlottesville','VA','22903','USA'),(4,'1800 Jefferson Park Ave','Unit 21','Charlottesville','VA','22903','USA'),(7,'2025 Ivy Rd','Apt 310','Charlottesville','VA','22903','USA'),(10,'245 Hereford Drive','Whyburn 319','Charlottesville','VA','22904','USA'),(3,'250 Alderman Rd','Room 112','Charlottesville','VA','22904','USA'),(2,'301 15th St NW','','Charlottesville','VA','22903','USA'),(6,'412 Rugby Rd','','Charlottesville','VA','22903','USA'),(5,'85 Engineers Way','','Charlottesville','VA','22904','USA'),(8,'Update your address','','Charlottesville','VA','22904','USA');
/*!40000 ALTER TABLE `Address` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Author`
--

DROP TABLE IF EXISTS `Author`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Author` (
  `author_id` int NOT NULL AUTO_INCREMENT,
  `first_name` varchar(50) NOT NULL,
  `last_name` varchar(50) NOT NULL,
  `gender` enum('Male','Female') NOT NULL,
  `birthdate` date NOT NULL,
  PRIMARY KEY (`author_id`),
  UNIQUE KEY `chk_unique_author` (`first_name`,`last_name`,`gender`,`birthdate`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Author`
--

LOCK TABLES `Author` WRITE;
/*!40000 ALTER TABLE `Author` DISABLE KEYS */;
INSERT INTO `Author` VALUES (7,'Anika','Patel','Female','1979-12-02'),(6,'Carlos','Rivera','Male','1983-03-08'),(2,'David','Okafor','Male','1972-09-30'),(1,'Helen','Brooks','Female','1968-04-12'),(5,'Laura','Schmidt','Female','1975-06-17'),(3,'Mei','Tanaka','Female','1980-01-05'),(4,'Robert','Hayes','Male','1965-11-21');
/*!40000 ALTER TABLE `Author` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `AuthorBook`
--

DROP TABLE IF EXISTS `AuthorBook`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `AuthorBook` (
  `author_id` int NOT NULL,
  `material_id` int NOT NULL,
  PRIMARY KEY (`author_id`,`material_id`),
  KEY `fk_authorbook_book` (`material_id`),
  CONSTRAINT `AuthorBook_ibfk_1` FOREIGN KEY (`author_id`) REFERENCES `Author` (`author_id`),
  CONSTRAINT `fk_authorbook_book` FOREIGN KEY (`material_id`) REFERENCES `Book` (`material_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `AuthorBook`
--

LOCK TABLES `AuthorBook` WRITE;
/*!40000 ALTER TABLE `AuthorBook` DISABLE KEYS */;
INSERT INTO `AuthorBook` VALUES (1,1),(2,2),(3,2),(4,3),(5,4),(2,5),(4,5),(6,6),(3,7),(7,7);
/*!40000 ALTER TABLE `AuthorBook` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Book`
--

DROP TABLE IF EXISTS `Book`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Book` (
  `material_id` int NOT NULL,
  `title` varchar(255) NOT NULL,
  `edition` int DEFAULT NULL,
  `isbn` char(13) NOT NULL,
  `year_published` smallint NOT NULL,
  PRIMARY KEY (`material_id`),
  UNIQUE KEY `isbn` (`isbn`),
  CONSTRAINT `fk_book_material` FOREIGN KEY (`material_id`) REFERENCES `Material` (`material_id`) ON DELETE CASCADE,
  CONSTRAINT `chk_book_edition` CHECK ((`edition` > 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Book`
--

LOCK TABLES `Book` WRITE;
/*!40000 ALTER TABLE `Book` DISABLE KEYS */;
INSERT INTO `Book` VALUES (1,'Introduction to Programming with Python',3,'9798000000014',2021),(2,'Data Structures and Algorithms in Java',2,'9798000000021',2020),(3,'Discrete Mathematics: A Proof-Based Approach',1,'9798000000038',2019),(4,'Computer Systems: From Gates to C',4,'9798000000045',2022),(5,'Algorithms: Design and Analysis',5,'9798000000052',2023),(6,'Foundations of Database Systems',2,'9798000000069',2018),(7,'Machine Learning Fundamentals',1,'9798000000076',2024),(12,'Sipser Book 2021 DMT 2',3,'9780357670583',2021);
/*!40000 ALTER TABLE `Book` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Cart`
--

DROP TABLE IF EXISTS `Cart`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Cart` (
  `cart_id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `last_updated` timestamp NOT NULL,
  `value` decimal(8,2) NOT NULL,
  `is_bought` tinyint(1) NOT NULL,
  PRIMARY KEY (`cart_id`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `Cart_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `chk_cart_value` CHECK ((`value` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Cart`
--

LOCK TABLES `Cart` WRITE;
/*!40000 ALTER TABLE `Cart` DISABLE KEYS */;
INSERT INTO `Cart` VALUES (1,4,'2026-08-28 14:12:00',35.00,1),(2,5,'2026-08-30 09:45:00',90.00,1),(3,6,'2026-09-02 18:20:00',25.50,0),(4,8,'2026-09-12 11:05:00',110.00,1),(5,7,'2026-09-15 16:30:00',68.00,0),(6,3,'2026-10-23 15:27:12',70.00,1),(7,4,'2026-10-20 10:00:00',40.00,0),(8,2,'2026-10-23 05:42:49',0.00,0),(9,5,'2026-09-20 10:00:00',25.50,1),(10,5,'2026-10-05 15:30:00',75.00,1),(11,5,'2026-10-10 12:15:00',40.00,1);
/*!40000 ALTER TABLE `Cart` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `CartListing`
--

DROP TABLE IF EXISTS `CartListing`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `CartListing` (
  `cart_id` int NOT NULL,
  `listing_id` int NOT NULL,
  `quantity` int NOT NULL,
  PRIMARY KEY (`cart_id`,`listing_id`),
  KEY `listing_id` (`listing_id`),
  CONSTRAINT `CartListing_ibfk_1` FOREIGN KEY (`cart_id`) REFERENCES `Cart` (`cart_id`),
  CONSTRAINT `CartListing_ibfk_2` FOREIGN KEY (`listing_id`) REFERENCES `Listing` (`listing_id`),
  CONSTRAINT `chk_cart_listing_qty` CHECK ((`quantity` > 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `CartListing`
--

LOCK TABLES `CartListing` WRITE;
/*!40000 ALTER TABLE `CartListing` DISABLE KEYS */;
INSERT INTO `CartListing` VALUES (1,1,2),(2,2,1),(2,8,1),(3,3,1),(4,7,2),(5,4,1),(5,9,1),(6,5,1),(7,6,1),(9,3,1),(10,7,1),(10,9,1),(11,6,1);
/*!40000 ALTER TABLE `CartListing` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `CatalogRequest`
--

DROP TABLE IF EXISTS `CatalogRequest`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `CatalogRequest` (
  `request_id` int NOT NULL AUTO_INCREMENT,
  `requester_id` int NOT NULL,
  `title` varchar(255) NOT NULL,
  `isbn` char(13) DEFAULT NULL,
  `note` text,
  `status` enum('Pending','Approved','Rejected') NOT NULL DEFAULT 'Pending',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `reviewed_at` timestamp NULL DEFAULT NULL,
  `reviewed_by` int DEFAULT NULL,
  PRIMARY KEY (`request_id`),
  KEY `requester_id` (`requester_id`),
  KEY `reviewed_by` (`reviewed_by`),
  CONSTRAINT `CatalogRequest_ibfk_1` FOREIGN KEY (`requester_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `CatalogRequest_ibfk_2` FOREIGN KEY (`reviewed_by`) REFERENCES `User` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `CatalogRequest`
--

LOCK TABLES `CatalogRequest` WRITE;
/*!40000 ALTER TABLE `CatalogRequest` DISABLE KEYS */;
/*!40000 ALTER TABLE `CatalogRequest` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Course`
--

DROP TABLE IF EXISTS `Course`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Course` (
  `course_id` int NOT NULL AUTO_INCREMENT,
  `course_name` varchar(255) NOT NULL,
  `department_id` int NOT NULL,
  `course_number` int NOT NULL,
  PRIMARY KEY (`course_id`),
  UNIQUE KEY `unique_dept_course_num` (`department_id`,`course_number`),
  KEY `fk_course_coursename` (`course_name`),
  CONSTRAINT `Course_ibfk_2` FOREIGN KEY (`department_id`) REFERENCES `Department` (`department_id`),
  CONSTRAINT `fk_course_coursename` FOREIGN KEY (`course_name`) REFERENCES `CourseName` (`course_name`) ON UPDATE CASCADE,
  CONSTRAINT `chk_course_num` CHECK ((`course_number` > 0))
) ENGINE=InnoDB AUTO_INCREMENT=113 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Course`
--

LOCK TABLES `Course` WRITE;
/*!40000 ALTER TABLE `Course` DISABLE KEYS */;
INSERT INTO `Course` VALUES (1,'Introduction to Information Technology',1,1010),(2,'Introduction to Programming',1,1110),(3,'Introduction to Programming',1,1111),(4,'Introduction to Programming',1,1112),(5,'Introduction to Programming',1,1113),(6,'Introduction to Computing: Explorations in Language, Logic, and Machines',1,1120),(7,'Special Topics in Computer Science',1,1501),(8,'Special Topics in Computer Science',1,1511),(9,'Data Structures and Algorithms 1',1,2100),(10,'Discrete Mathematics',1,2102),(11,'Software Development Methods',1,2110),(12,'Discrete Mathematics and Theory 1',1,2120),(13,'Computer Systems and Organization 1',1,2130),(14,'Program and Data Representation',1,2150),(15,'Digital Logic Design',1,2330),(16,'Special Topics in Computer Science',1,2501),(17,'CS Education Practicum',1,2910),(18,'Independent Study',1,2993),(19,'Data Structures and Algorithms 2',1,3100),(20,'Theory of Computation',1,3102),(21,'Discrete Mathematics and Theory 2',1,3120),(22,'Computer Systems and Organization 2',1,3130),(23,'Software Development Essentials',1,3140),(24,'HCI in Software Development',1,3205),(25,'Software Engineering',1,3240),(26,'Software Testing',1,3250),(27,'Computer Architecture',1,3330),(28,'Special Topics in Computer Science',1,3501),(29,'Introduction to Cybersecurity',1,3710),(30,'Algorithms',1,4102),(31,'Principles of Software Design',1,4240),(32,'Internet Scale Applications',1,4260),(33,'Advanced Computer Architecture',1,4330),(34,'Operating Systems',1,4414),(35,'Dependable Computing Systems',1,4434),(36,'Introduction to Parallel Computing',1,4444),(37,'Computer Networks',1,4457),(38,'Internet Engineering',1,4458),(39,'Special Topics in Computer Science',1,4501),(40,'Programming Languages',1,4610),(41,'Compilers',1,4620),(42,'Defense Against the Dark Arts',1,4630),(43,'Programming Languages for Web Applications',1,4640),(44,'Artificial Intelligence',1,4710),(45,'Mobile Application Development',1,4720),(46,'Computer Game Design',1,4730),(47,'Cloud Computing',1,4740),(48,'Database Systems',1,4750),(49,'Electronic Commerce Technologies',1,4753),(50,'Network Security',1,4760),(51,'Natural Language Processing',1,4770),(52,'Reinforcement Learning',1,4771),(53,'Machine Learning',1,4774),(54,'Information Retrieval',1,4780),(55,'Introduction to Computer Graphics',1,4810),(56,'Capstone Practicum I',1,4970),(57,'Capstone Practicum II',1,4971),(58,'Capstone Research',1,4980),(59,'Capstone Technical Report',1,4991),(60,'Independent Study',1,4993),(61,'Distinguished BA Majors Research',1,4998),(62,'Programming and Systems for Data Science',1,5010),(63,'Foundations of Computer Science',1,5012),(64,'Computation as a Research Tool',1,5014),(65,'Real-Time Systems',1,5487),(66,'Selected Topics in Computer Science',1,5501),(67,'Security in Information Systems',1,5787),(68,'Cloud Computing',1,6111),(69,'Theory of Computation',1,6160),(70,'Design and Analysis of Algorithms',1,6161),(71,'Computer Science Perspectives',1,6190),(72,'Introduction to Cryptography',1,6222),(73,'Software Engineering',1,6240),(74,'Machine Learning',1,6316),(75,'Mobile and IoT Security',1,6333),(76,'Computer Architecture',1,6354),(77,'Performance Analysis of Communication Networks',1,6415),(78,'Dependable Computing Systems',1,6434),(79,'Introduction to Parallel Computing',1,6444),(80,'Operating Systems',1,6456),(81,'Human-Robot Interaction',1,6465),(82,'Text Mining',1,6478),(83,'Special Topics in Computer Science',1,6501),(84,'Programming Languages',1,6610),(85,'Compilers',1,6620),(86,'Data Mining - Principles and Algorithms',1,6666),(87,'Database Systems',1,6750),(88,'Signal Processing, Machine Learning and Control',1,6762),(89,'Cyber-Physical Systems: Formal Methods, Safety and Security',1,6763),(90,'Advances in Software Testing',1,6777),(91,'Computer Graphics',1,6840),(92,'Software Analysis and Applications',1,6888),(93,'Industrial Applications',1,6890),(94,'Independent Study',1,6993),(95,'Computer Networks',1,7457),(96,'Selected Topics in Computer Science',1,7501),(97,'Advanced Compilers',1,7620),(98,'Independent Study',1,7993),(99,'Supervised Project Research',1,7995),(101,'Special Topics in Computer Science',1,8501),(102,'Topics in Software Engineering',1,8524),(103,'Topics in Computer Architecture',1,8535),(104,'Topics in Programming Languages',1,8561),(105,'Topics in Database Systems',1,8575),(106,'Graduate Teaching Instruction',1,8897),(107,'Thesis',1,8999),(108,'Graduate Teaching Instruction',1,9897),(109,'Dissertation',1,9999);
/*!40000 ALTER TABLE `Course` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `CourseMaterial`
--

DROP TABLE IF EXISTS `CourseMaterial`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `CourseMaterial` (
  `course_id` int NOT NULL,
  `material_id` int NOT NULL,
  PRIMARY KEY (`course_id`,`material_id`),
  KEY `fk_coursematerial_material` (`material_id`),
  CONSTRAINT `CourseMaterial_ibfk_1` FOREIGN KEY (`course_id`) REFERENCES `Course` (`course_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_coursematerial_material` FOREIGN KEY (`material_id`) REFERENCES `Material` (`material_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `CourseMaterial`
--

LOCK TABLES `CourseMaterial` WRITE;
/*!40000 ALTER TABLE `CourseMaterial` DISABLE KEYS */;
INSERT INTO `CourseMaterial` VALUES (2,1),(3,1),(4,1),(9,2),(12,3),(13,4),(22,4),(19,5),(48,6),(53,7),(13,8),(12,9);
/*!40000 ALTER TABLE `CourseMaterial` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `CourseName`
--

DROP TABLE IF EXISTS `CourseName`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `CourseName` (
  `course_name` varchar(255) NOT NULL,
  `description` text,
  `credits` int NOT NULL,
  PRIMARY KEY (`course_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `CourseName`
--

LOCK TABLES `CourseName` WRITE;
/*!40000 ALTER TABLE `CourseName` DISABLE KEYS */;
INSERT INTO `CourseName` VALUES ('Advanced Compilers','Study of advanced compilation techniques with a focus on code generation and optimization techniques, advanced execution environments, and compilation of emerging programming languages.',3),('Advanced Computer Architecture','NOTE: This course is being redesigned for the new curriculum. Provides an overview of modern microprocessor design. The topics covered in the course will include the design of super-scalar processors and their memory systems, and the fundamentals of multi-core processor design.',3),('Advances in Software Testing','This course will examine fundamental software testing techniques, the state-of-the-art in software testing, and open challenges and research problems in testing. Topics include fault and failure models, test coverage criteria, automated test generation, test oracles, testing evolving software, and testing in specific application domains and cutting-edge software development environments.',3),('Algorithms','NOTE: This course is being redesigned for the new curriculum. Introduces the analysis of algorithms and the effects of data structures on them. Algorithms selected from areas such as sorting, searching, shortest paths, greedy algorithms, backtracking, divide-and-conquer, and dynamic programming. Data structures include heaps and search, splay, and spanning trees. Analysis techniques include asymtotic worst case, expected time, amortized analysis, and reductions between problems.',3),('Artificial Intelligence','Introduces artificial intelligence. Covers fundamental concepts and techniques and surveys selected application areas. Core material includes state space search, logic, and resolution theorem proving. Application areas may include expert systems, natural language understanding, planning, machine learning, or machine perception. Provides exposure to AI implementation methods, emphasizing programming in Common LISP.',3),('Capstone Practicum I','This course is one option in the CS fourth-year thesis track. Under the practicum track, students will take two 3-credit courses, CS 4970 and CS 4971. These courses would form a year-long group-based and project-based practicum class. There would be an actual customer, which could be either internal (the course instructor, other CS professors, etc.) or external (local companies, local non-profits, etc.).',3),('Capstone Practicum II','This course is one option in the CS fourth-year thesis track and is the continuation from CS 4970. Under the practicum track, students will take two 3-credit courses, CS 4970 and CS 4971. These courses would form a year-long group-based and project-based practicum class. There would be an actual customer, which could be either internal (the course instructor, other CS professors, etc.) or external (local companies, local non-profits, etc.).',3),('Capstone Research','This course is one option in the CS fourth-year thesis track. Students will seek out a faculty member as an advisor, and do an independent project with said advisor. Instructors can give the 3 credits across multiple semesters, if desired. This course is designed for students who are doing research, and want to use that research for their senior thesis. Note that this track could also be an implementation project, including a group-based project.',3),('Capstone Technical Report','Supports the writing of the technical report component of the fourth-year thesis, credit for which is given in STS 4600. Students will write the report assuming a non-technical audience. The course is part of the CS 4XXX elective option in the fourth-year CS thesis track.',0),('Cloud Computing','Investigates the architectural foundations of the various cloud platforms, as well as examining both current cloud computing platforms and modern cloud research. Student assignments utilize the major cloud platforms.',3),('Compilers','Provides an introduction to the field of compilers, which translate programs written in high-level languages to a form that can be executed. The course covers the theories and mechanisms of compilation tools. Students will learn the core ideas behind compilation and how to use software tools such as lex/flex, yacc/bison to build a compiler for a non-trivial programming language.',3),('Computation as a Research Tool','This course is an introduction to programming for students who will be using computational methods for their research but are not computer science or computer engineering students. No previous programming experience is required. We use a multi-language/multi-domain approach. The first part of the course covers basic programming concepts for a given language. The last third of the course splits into domain specific tracks of interest to students.',3),('Computer Architecture','NOTE: This course is being updated for the new curriculum. Includes the organization and architecture of computer systems hardware; instruction set architectures; addressing modes; register transfer notation; processor design and computer arithmetic; memory systems; hardware implementations of virtual memory, and input/output control and devices.',3),('Computer Game Design','This course will introduce students to the concepts and tools used in the development of modern 2-D and 3-D real-time interactive computer video games. Topics covered in this include graphics, parallel processing, human-computer interaction, networking, artificial intelligence, and software engineering.',3),('Computer Graphics','Analyzes display devices, line and circle generators; clippings and windowing; data structures; 2-D picture transformations; hidden line and surface algorithms; shading algorithms; free form surfaces; color graphics; 3-D picture transformation. Cross-listed as ECE 6435.',3),('Computer Networks','A first course in communication networks for upper-level undergraduate students. Topics include the design of modern communication networks; point-to-point and broadcast network solutions; advanced issues such as Gigabit networks; ATM networks; and real-time communications. Cross-listed as ECE 4457.',3),('Computer Science Perspectives','This ??cclimation??seminar helps new graduate students become productive researchers. Faculty and visitors speak on a wide variety of research topics, as well as on tools available to researchers, including library resources, various operating systems, UNIX power tools, programming languages, software development and version control systems, debugging tools, user interface toolkits, word processors, publishing systems, HTML, JAVA, browsers, Web tools, and personal time management.',3),('Computer Systems and Organization 1','This course covers topics on the computer architecture abstraction hierarchy ranging from a step above silicon to a step below modern programming languages. Students in this course will learn to write low-level code in C and Assembly, how data is stored in memory, the basics of hardware design from gates and registers through general-purpose computers, and legal, ethical, and security issues related to these topics.',4),('Computer Systems and Organization 2','A second course in computer systems, this course will explore a more realistic model of processors and how they and the operating system work together to provide various functionality we depend on as application programmers. Course topics include permission models, system architecture, concurrency, virtual memory, cryptographic primitives, and TCP/IP networking.',4),('CS Education Practicum','An overview of computer science education for undergraduate students. Topics include ethics, diversity, tutoring and teaching techniques, and classroom management. Students enrolled in this course serve as a teaching assistant for a computer science course as part of their coursework.',1),('Cyber-Physical Systems: Formal Methods, Safety and Security','Cyber-physical systems (CPS) are smart systems that include co-engineered interacting networks of physical and computational components. This course will teach students the required skills to analyze the CPS that are all around us, so that when they contribute to the design of CPS, they are able to understand important safety and security aspects and feel confident designing and analyzing CPS systems.',3),('Data Mining - Principles and Algorithms','This graduate-level course introduces the fundamental techniques, algorithms, and applications of data mining. Topics to be covered include frequent pattern mining, clustering, classification, anomaly detection, feature selection, graph and network analysis, correlation analysis, distance/similarity metric learning, streaming data mining, spatiotemporal data mining, visualization of patterns, recommendation systems, and evaluation and validation.',3),('Data Structures and Algorithms 1','A second course in computing with an emphasis on foundational data structures and program analysis. The course provides a introduction to object oriented programming and the Java programming language, concurrency, and inheritance / polymorphism. Additionally, foundational data structures and related algorithms / analysis are studied. These include lists, stacks, queues, trees, hash tables, and priority queues.',4),('Data Structures and Algorithms 2','Builds upon previous analysis of algorithms and the effects of data structures on them. Algorithms selected from areas such as searching, shortest paths, greedy algorithms, backtracking, divide-and-conquer, dynamic programming, and machine learning. Analysis techniques include asymptotic worst case, expected time, amortized analysis, and reductions.',3),('Database Systems','Introduces the fundamental concepts for design and development of database systems. Emphasizes relational data model and conceptual schema design using ER model, practical issues in commercial database systems, database design using functional dependencies, and other data models. Develops a working relational database for a realistic application.',3),('Defense Against the Dark Arts','Viruses, worms, and other malicious software are an ever-increasing threat to computer systems. There is an escalating battle between computer security specialists and the designers of malicious software. This course provides an essential understanding of the techniques used by both sides of the computer security battle.',3),('Dependable Computing Systems','Focuses on techniques for designing & analyzing dependable computer-based systems. Topics include basic dependability concepts & attributes, fault models & effects, combinatorial & state-space modeling, hardware redundancy, error detecting & correcting codes, time redundancy, software fault tolerance, checkpointing & recovery, reliable networked systems, error detection techniques, & experimental dependability evaluation techniques.',3),('Design and Analysis of Algorithms','Analyzes concepts in algorithm design, problem solving strategies, proof techniques, complexity analysis, upper and lower bounds, sorting and searching, graph algorithms, geometric algorithms, probabilistic algorithms, intractability and NP-completeness, transformations, and approximation algorithms.',3),('Digital Logic Design','NOTE: This course is no longer required for CS majors. Introduction to analysis and design of digital systems from switches to gates to components to CPU. Analysis and design of combinational and sequential components including multiplexers and demultiplexers, decoders and encoders, comparators, adders and ALU, registers and register files, counters and timers, RTL design, culminating in the design of a simple programmable processor. 10-12 studio design activities. Cross-listed as ECE 2330.',3),('Discrete Mathematics','NOTE: This course is no longer being offered. See CS 2120. Introduces discrete mathematics and proof techniques involving first order predicate logic and induction. Application areas include finite and infinite sets, elementary combinatorial problems, and graph theory. Development of tools and mechanisms for reasoning about discrete problems.',3),('Discrete Mathematics and Theory 1','Introduces discrete mathematics and proof techniques involving first order predicate logic and induction. Application areas include sets, tuples, functions, relations, and combinatorial problems.',3),('Discrete Mathematics and Theory 2','The goal of this course is to understand the fundamental limits on what can be efficiently computed. These limits reveal properties about information, communication, and computing, as well as practical issues about how to solve problems. Introduces computation theory including grammars, automata, and Turing machines.',3),('Dissertation','Formal record of student commitment to doctoral research under the guidance of a faculty advisor. May be repeated as necessary.',12),('Distinguished BA Majors Research','Required for Distinguished Majors completing the Bachelor of Arts degree in the College of Arts and Sciences. An introduction to computer science research and the writing of a Distinguished Majors thesis.',3),('Electronic Commerce Technologies','History of Internet and electronic commerce on the web; case studies of success and failure; cryptographic techniques for privacy, security, and authentication; digital money; transaction processing; wired and wireless access technologies; Java; streaming multimedia; XML; Bluetooth. Defining, protecting, growing, and raising capital for an e-business.',3),('Foundations of Computer Science','Provide a foundation in discrete mathematics, data structures, algorithmic design and implementation, computational complexity, parallel computing, and data integrity and consistency for non-CS, non-CpE students. Case studies and exercises will be drawn from real-world examples (e.g., bioinformatics, public health, marketing, and security).',3),('Graduate Teaching Instruction','For master?? students who are teaching assistants.',6),('HCI in Software Development','Human-computer interaction and user-centered design in the context of software engineering. Examines the fundamental principles of human-computer interaction. Includes evaluating a system?? usability based on well-defined criteria; user and task analysis, as well as conceptual models and metaphors; the use of prototyping for evaluating design alternatives; and physical design of software user-interfaces, including windows, menus, and commands.',3),('Human-Robot Interaction','Interactions between robots and humans are influenced by form, function and expectations. Quantitative techniques evaluate performance of specific tasks and functions. Qualitative techniques are used to evaluate the interaction and to understand expectations and perceptions of the human side of the interaction. Students use humanoid robots to develop and evaluate interactions within a specific application context.',3),('Independent Study','In-depth study of a computer science or computer engineering problem by an individual student in close consultation with departmental faculty. This version of Independent Study is appropriate for students who have not completed CS 3140.',3),('Industrial Applications','A graduate student returning from Curricular Practical Training can use this course to claim one credit hour of academic credit after successfully reporting, orally and in writing, a summary of the CPT experience to his/her academic advisor.',1),('Information Retrieval','An introduction to modern information retrieval technologies. Topics include indexing, query processing, document ranking, query recommendation, personalization, and other current topics in information retrieval. Students develop a custom search engine as part of this course.',3),('Internet Engineering','An advanced course on computer networks on the technologies and protocols of the Internet. Topics include the design principles of the Internet protocols, including TCP/IP, the Domain Name System, routing protocols, and network management protocols. A set of laboratory exercises covers aspects of traffic engineering in a wide-area network.',3),('Internet Scale Applications','A survey of methods for building large-scale internet websites and mobile apps, with a focus on how theory meets practice. Topics covered include performance engineering, scaling, security, and large team software engineering. Results in students building a working scalable online application.',3),('Introduction to Computer Graphics','Introduces the fundamentals of three-dimensional computer graphics: rendering, modeling, and animation. Students learn how to represent three-dimensional objects (modeling) and the movement of those objects over time (animation). Students learn and implement the standard rendering pipeline, defined as the stages of turning a three-dimensional model into a shaded, lit, texture-mapped two-dimensional image.',3),('Introduction to Computing: Explorations in Language, Logic, and Machines','This course is an introduction to the most important ideas in computing. It focuses on the big ideas in computer science including the major themes of recursive definitions, universality, and abstraction. It covers how to describe information processes by defining procedures using the Scheme and Python programming languages, how to analyze the costs required to carry out a procedure, and the fundamental limits of what can be computed.',3),('Introduction to Cryptography','This course will provide an introduction to modern cryptography and its applications to computer security. This course will cover the fundamentals of symmetric cryptography (i.e., encryption and message authentication) and public-key cryptography (i.e., key-exchange and signatures) as well as cryptographic protocols like zero-knowledge proof systems.',3),('Introduction to Cybersecurity','Introduces students to the fields of cybersecurity. Both non-technical issues, such as ethics and policy, and technical issues are covered. Students see and experiment with a wide range of areas within cybersecurity, including: binary exploitation, encryption, digital forensics, networks, and modern threats.',3),('Introduction to Information Technology','How computers create, preserve, manipulate and communicate information and the concepts and tools used to that end. Units include how computers work, web technologies, creating web pages, algorithms and logic, basic programming, and solving problems with spreadsheets. Students will learn to recognize computational problems and develop basic skill sets to solve future problems in their discipline of study. No prior programming experience required. Cannot be taken for credit by students in SEAS.',3),('Introduction to Parallel Computing','Introduces the student to the basics of high-performance parallel computing and the national cyber-infrastructure. The course is targeted for both computer science students and students from other disciplines who want to learn how to significantly increase the performance of applications.',3),('Introduction to Programming','A first course in programming, software development, and computer science. Introduces computing fundamentals and an appreciation for computational thinking. No previous programming experience required. Note: CS 1110, 1111, 1112, 1113, and 1120 provide different approaches to teaching the same core material; students may only receive credit for one of these courses.',3),('Machine Learning','An introduction to machine learning: the study of algorithms that improve their performance through experience. Covers both machine learning theory and algorithms. Introduces algorithms, theory, and applications related to both supervised and unsupervised learning, including regression, classification, and optimization and major algorithm families for each.',3),('Mobile and IoT Security','This course focuses on aspects of system security that arise in this challenging and ever-evolving space of mobile communication systems, primarily focusing on smartphones and IoT platforms. One of the main goals of the course is to improve knowledge and awareness of security issues faced by mobile application and system developers. The material will cover standards and research challenges in both deployed and future systems.',3),('Mobile Application Development','Mobile computing devices have become ubiquitous in our communities. In this course, we focus on the creation of mobile solutions for various modern platforms, including major mobile operating systems. Topics include mobile device architecture, programming languages, software engineering, user interface design, and app distribution.',3),('Natural Language Processing','This course explores Natural Language Processing (NLP), examining how computers are trained to understand and process human language. Students will gain a thorough understanding of both core NLP concepts and advanced techniques, including text analysis, language modeling, machine translation, question answering, text generation, conversation modeling, and the latest advancements in large language models.',3),('Network Security','This course covers the principles of secure network communications and the application of network security. Topics include: attack types, attack surfaces, attack phases, network security devices.(a)symmetric key encryption, cryptographic hash function, authentication/identification techniques, key distribution, and data integrity assurance. Also, currently used security mechanisms and protocols will be discussed.',3),('Operating Systems','Analyzes process communication and synchronization; resource management; virtual memory management algorithms; file systems; and networking and distributed systems.',3),('Performance Analysis of Communication Networks','Analyzes the topologies arising in communication networks; queuing theory; Markov Chains and ergodicity conditions; theory of regenerative processes; routing algorithms; multi-access and random-access transmission algorithms; mathematical methodologies for throughput and delay analyses and evaluations; performance evaluation; performance monitoring; local area networks (LANs); interactive LANs. Cross-listed as ECE 6415.',3),('Principles of Software Design','Focuses on techniques for software design in the development of large and complex software systems. Topics will include software architecture, modeling (including UML), object-oriented design patterns, and processes for carrying out analysis and design. More advanced or recent developments may be included at the instructor?? discretion. The course will balance an emphasis on design principles with an understanding of how to apply techniques and methods to create successful software systems.',3),('Program and Data Representation','NOTE: This course is no longer being offered. Introduces programs and data representation at the machine level. Data structuring techniques and the representation of data structures during program execution. Operations and control structures and their representation during program execution. Representations of numbers, arithmetic operations, arrays, records, recursion, hashing, stacks, queues, trees, graphs, and related concepts.',3),('Programming and Systems for Data Science','The objective of this course is to introduce basic data analysis techniques including data analysis at scale, in the context of real-world domains such as bioinformatics, public health, marketing, security, etc. For the purpose of facilitating data manipulation and analysis, students will be introduced to essential programming techniques in Python, an increasingly prominent language for data science and ??ig data??manipulation.',3),('Programming Languages','Presents the fundamental concepts of programming language design and implementation. Emphasizes language paradigms and implementation issues. Develops working programs in languages representing different language paradigms. Many programs oriented toward language implementation issues.',3),('Programming Languages for Web Applications','Presents programming languages and implementations used in developing web applications. Both client and server side languages are presented as well as database languages. In addition, frameworks that enable interactive web pages are discussed as well as formatting languages. Language features and efficiencies including scoping, parameter passing, object orientation, just in time compilation and dynamic binary translation are included.',3),('Real-Time Systems','This course presents the underlying theory, concepts, and practice for real-time systems, such as avionics, process control, space travel, mobile computing and ubiquitous computing. The goals of the course include: introducing the unique problems that arise when time constraints are imposed on systems, identifying basic theory and the boundary between what is known today and what is still research, stressing a systems integration viewpoint in the sense of showing how everything fits together rather than presenting a collection of isolated solutions, and addressing multiprocessing and distributed systems. This course also presents some of the basic results from what might be called the classical technology of real-time computing and presents these results in the context of new applications of this technology in ubiquitous/pervasive computer systems.',3),('Reinforcement Learning','This course aims to give an introduction to basic ideas and concepts of RL while avoiding deep dive in mathematical treatments. The course will help the student build an intuitive understanding of RL and give students hands-on experience on small-scale RL problems.',3),('Security in Information Systems','This course focuses on security as an aspect of a variety of software systems. We will consider software implementations of security related policies in the context of operating systems, networks, and data bases. Topics include: operating system protection mechanisms, intrusion detection systems, formal models of security, cryptography and associated security protocols, data base security, worms, viruses, network and distributed system security, and policies of privacy and confidentiality.',3),('Selected Topics in Computer Science','Content varies annually, depending on students??needs and interests. Recent topics included the foundations of computation, artificial intelligence, database design, real-time systems, Internet engineering, and electronic design automation.',3),('Signal Processing, Machine Learning and Control','This is a core Cyber Physical Systems (CPS) class. It provides fundamental core material in signal processing, machine learning, and feedback control. However, the material is not presented in a traditional manner and does not replace deep domain expertise in these topics. Rather, the principles and skills taught in this class highlight the intersection of the cyber and the physical.',3),('Software Analysis and Applications','This course provides an overview of the state of the art in software analysis including static and dynamic analysis techniques and verification and validation. It explores the various ways that the analyses are used to predict software behavior. The applications include inference, symbolic execution, fault localization, model checking, security and performance. The course combines theory with practical implementation and usage.',3),('Software Development Essentials','A first course in software engineering and software construction, this course focuses on bringing the programming concepts learned in a first course in data structures and algorithms together to begin to teach students how to build more complex systems. The course covers introductory topics in testing, software design principles, design patterns, functional programming, and data storage and manipulation.',3),('Software Development Methods','NOTE: This course is no longer being offered. A second course in computing with an emphasis on modern software development and principles central to computer science. Topics include software requirements, testing, object-oriented design, abstraction, encapsulation, recursion, and time-complexity.',3),('Software Engineering','Analyzes modern software engineering practice for multi-person projects; methods for requirements specification, design, implementation, verification, and maintenance of large software systems; advanced software development techniques and large project management approaches; project planning, scheduling, resource management, accounting, configuration control, and documentation. Formerly known as Advanced Software Development Techniques.',3),('Software Testing','An introduction to testing for assuring software quality. Covers concepts and techniques for testing software, including testing at the unit, module, subsystem, and system levels; automatic and manual techniques for generating and validating test data; the testing process; static vs. dynamic analysis; functional testing; inspections; testing in specific application domains; and reliability assessment.',3),('Special Topics in Computer Science','Content varies, depending on instructor interests and the needs of the Department. Taught strictly at the undergraduate level. Prerequisite: Instructor permission; additional specific requirements vary with topics.',3),('Supervised Project Research','Formal record of student commitment to project research for the Master of Computer Science degree under the guidance of a faculty advisor.',3),('Text Mining','Given the dominance of text information over the Internet, mining high-quality information from text becomes increasingly critical. In this course, we will cover important topics in text mining including: text analysis techniques, basic natural language processing algorithms, text categorization and clustering, sentiment analysis, social network and social media analysis, and probabilistic topic models.',3),('Theory of Computation','NOTE: This course is no longer being offered. Introduces computation theory including grammars, finite state machines, pushdown automata, and Turing machines.',3),('Thesis','Formal record of student commitment to thesis research for the Master of Science degree under the guidance of a faculty advisor. May be repeated as necessary.',12),('Topics in Computer Architecture','Studies selected advances in the architecture of computer systems. May include distribution processor systems, memory hierarchies, and secondary storage management schemes.',3),('Topics in Database Systems','Analyzes the implementation of database systems, concurrent and distributed access, backup, and security; query languages and optimization of query access; multi-attribute dependencies and retrieval. Data warehousing and web-based data systems are explored.',3),('Topics in Programming Languages','Studies selected advanced topics in design, definition, and implementation of programming languages. Typical recent topics: parallel language design; formal semantics of programs. May be repeated for credit when the topics vary.',3),('Topics in Software Engineering','A special topics course in software engineering. Topics are determined by the individual instructor, but might include software reliability; engineering real-time systems; managing large software projects; resource estimation; validation and verification; or advanced programming environments.',3);
/*!40000 ALTER TABLE `CourseName` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Department`
--

DROP TABLE IF EXISTS `Department`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Department` (
  `department_id` int NOT NULL AUTO_INCREMENT,
  `department_name` varchar(50) NOT NULL,
  `department_abbr` varchar(10) NOT NULL,
  PRIMARY KEY (`department_id`),
  UNIQUE KEY `department_name` (`department_name`),
  UNIQUE KEY `department_abbr` (`department_abbr`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Department`
--

LOCK TABLES `Department` WRITE;
/*!40000 ALTER TABLE `Department` DISABLE KEYS */;
INSERT INTO `Department` VALUES (1,'Computer Science','CS');
/*!40000 ALTER TABLE `Department` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Listing`
--

DROP TABLE IF EXISTS `Listing`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Listing` (
  `listing_id` int NOT NULL AUTO_INCREMENT,
  `seller_id` int NOT NULL,
  `material_id` int NOT NULL,
  `unit_price` decimal(8,2) NOT NULL,
  `listing_date` date NOT NULL,
  `description` text NOT NULL,
  `quantity` int NOT NULL,
  `listing_condition` enum('Like New','Very Good','Good','Fair','Poor') NOT NULL,
  PRIMARY KEY (`listing_id`),
  KEY `seller_id` (`seller_id`),
  KEY `material_id` (`material_id`),
  CONSTRAINT `Listing_ibfk_1` FOREIGN KEY (`seller_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `Listing_ibfk_2` FOREIGN KEY (`material_id`) REFERENCES `Material` (`material_id`),
  CONSTRAINT `chk_listing_price` CHECK ((`unit_price` > 0)),
  CONSTRAINT `chk_listing_qty` CHECK ((`quantity` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Listing`
--

LOCK TABLES `Listing` WRITE;
/*!40000 ALTER TABLE `Listing` DISABLE KEYS */;
INSERT INTO `Listing` VALUES (1,2,1,35.00,'2026-08-20','Lightly highlighted, no missing pages.',1,'Good'),(2,3,2,60.00,'2026-08-22','Like new, used for one semester.',2,'Like New'),(3,4,3,25.50,'2026-08-25','Some notes in margins of chapters 1-3.',1,'Fair'),(4,5,4,48.00,'2026-08-27','Cover slightly worn, interior clean.',1,'Good'),(5,2,5,70.00,'2026-09-01','Hardcover, excellent condition.',0,'Like New'),(6,6,6,40.00,'2026-09-03','Includes unused online access code.',1,'Good'),(7,7,7,55.00,'2026-09-05','Brand new, still in shrink wrap.',3,'Like New'),(8,3,8,30.00,'2026-09-08','Complete breadboard lab kit, all parts included.',2,'Good'),(9,8,9,20.00,'2026-09-10','Scientific calculator, works perfectly.',1,'Good');
/*!40000 ALTER TABLE `Listing` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Material`
--

DROP TABLE IF EXISTS `Material`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Material` (
  `material_id` int NOT NULL AUTO_INCREMENT,
  `type` enum('Book','Technology','Other') NOT NULL,
  PRIMARY KEY (`material_id`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Material`
--

LOCK TABLES `Material` WRITE;
/*!40000 ALTER TABLE `Material` DISABLE KEYS */;
INSERT INTO `Material` VALUES (1,'Book'),(2,'Book'),(3,'Book'),(4,'Book'),(5,'Book'),(6,'Book'),(7,'Book'),(8,'Technology'),(9,'Technology'),(12,'Book');
/*!40000 ALTER TABLE `Material` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Message`
--

DROP TABLE IF EXISTS `Message`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Message` (
  `message_id` int NOT NULL AUTO_INCREMENT,
  `timestamp` timestamp NOT NULL,
  `sender_id` int NOT NULL,
  `receiver_id` int NOT NULL,
  `content` text NOT NULL,
  `is_deleted` tinyint(1) NOT NULL,
  PRIMARY KEY (`message_id`),
  KEY `sender_id` (`sender_id`),
  KEY `receiver_id` (`receiver_id`),
  CONSTRAINT `Message_ibfk_1` FOREIGN KEY (`sender_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `Message_ibfk_2` FOREIGN KEY (`receiver_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `chk_no_self_message` CHECK ((`sender_id` <> `receiver_id`))
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Message`
--

LOCK TABLES `Message` WRITE;
/*!40000 ALTER TABLE `Message` DISABLE KEYS */;
INSERT INTO `Message` VALUES (1,'2026-08-26 10:02:00',4,2,'Hi! Is the Python textbook still available?',0),(2,'2026-08-26 10:15:00',2,4,'Yes it is. Happy to meet at Clark Hall.',0),(3,'2026-08-29 13:40:00',5,3,'Does the DSA book come with any notes?',0),(4,'2026-08-29 14:05:00',3,5,'No notes, it is basically new.',0),(5,'2026-09-11 08:30:00',8,7,'Can you do $50 each for two copies?',1),(6,'2026-09-11 09:12:00',7,8,'Sorry, $55 is firm. Still brand new!',0),(7,'2026-10-19 17:25:00',3,2,'Would you take $65 for the Algorithms book?',0);
/*!40000 ALTER TABLE `Message` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `Transaction`
--

DROP TABLE IF EXISTS `Transaction`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `Transaction` (
  `transaction_id` int NOT NULL AUTO_INCREMENT,
  `buyer_id` int NOT NULL,
  `cart_id` int NOT NULL,
  `date_time` timestamp NOT NULL,
  `price` decimal(8,2) NOT NULL,
  `status` enum('Proposed','Submitted','Paid','Cancelled','Deleted') NOT NULL,
  PRIMARY KEY (`transaction_id`),
  UNIQUE KEY `cart_id` (`cart_id`),
  KEY `buyer_id` (`buyer_id`),
  CONSTRAINT `Transaction_ibfk_1` FOREIGN KEY (`buyer_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `Transaction_ibfk_2` FOREIGN KEY (`cart_id`) REFERENCES `Cart` (`cart_id`),
  CONSTRAINT `chk_trans_price` CHECK ((`price` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `Transaction`
--

LOCK TABLES `Transaction` WRITE;
/*!40000 ALTER TABLE `Transaction` DISABLE KEYS */;
INSERT INTO `Transaction` VALUES (1,4,1,'2026-08-28 14:15:00',35.00,'Paid'),(2,5,2,'2026-08-30 09:50:00',90.00,'Paid'),(3,6,3,'2026-09-02 18:25:00',25.50,'Cancelled'),(4,8,4,'2026-09-12 11:10:00',110.00,'Paid'),(5,7,5,'2026-09-15 16:35:00',68.00,'Proposed'),(6,5,9,'2026-09-20 10:05:00',25.50,'Paid'),(7,5,10,'2026-10-05 15:35:00',75.00,'Submitted'),(8,5,11,'2026-10-10 12:20:00',40.00,'Cancelled'),(9,3,6,'2026-10-23 15:27:12',70.00,'Submitted');
/*!40000 ALTER TABLE `Transaction` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `User`
--

DROP TABLE IF EXISTS `User`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `User` (
  `user_id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL,
  `password` varchar(128) NOT NULL,
  `email` varchar(255) NOT NULL,
  `phone_number` varchar(15) NOT NULL,
  `address_id` int NOT NULL,
  `first_name` varchar(50) NOT NULL,
  `last_name` varchar(50) NOT NULL,
  `is_admin` tinyint(1) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL DEFAULT '0',
  `is_staff` tinyint(1) NOT NULL DEFAULT '0',
  `date_joined` datetime(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `deleted_at` datetime(6) DEFAULT NULL,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `username` (`username`),
  UNIQUE KEY `email` (`email`),
  KEY `address_id` (`address_id`),
  CONSTRAINT `User_ibfk_1` FOREIGN KEY (`address_id`) REFERENCES `Address` (`address_id`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `User`
--

LOCK TABLES `User` WRITE;
/*!40000 ALTER TABLE `User` DISABLE KEYS */;
INSERT INTO `User` VALUES (1,'admin_jane','pbkdf2_sha256$mock$admin1','jane.admin@example.edu','434-555-0101',5,'Jane','Doe',1,'2026-11-08 18:52:11.615620',1,1,'2026-11-03 04:21:53.609995',1,NULL),(2,'alex_m','pbkdf2_sha256$mock$alex2','alex.martin@example.edu','434-555-0102',1,'Alex','Martin',0,'2026-11-08 18:52:12.225556',0,0,'2026-11-03 04:21:53.609995',1,NULL),(3,'priya_k','pbkdf2_sha256$mock$priya3','priya.kumar@example.edu','434-555-0103',2,'Priya','Kumar',0,NULL,0,0,'2026-11-03 04:21:53.609995',1,NULL),(4,'sam_lee','pbkdf2_sha256$mock$sam4','sam.lee@example.edu','434-555-0104',3,'Sam','Lee',0,NULL,0,0,'2026-11-03 04:21:53.609995',1,NULL),(5,'maria_g','pbkdf2_sha256$mock$maria5','maria.garcia@example.edu','434-555-0105',4,'Maria','Garcia',0,NULL,0,0,'2026-11-03 04:21:53.609995',1,NULL),(6,'tom_n','pbkdf2_sha256$mock$tom6','tom.nguyen@example.edu','434-555-0106',6,'Tom','Nguyen',0,NULL,0,0,'2026-11-03 04:21:53.609995',1,NULL),(7,'olivia_w','pbkdf2_sha256$mock$olivia7','olivia.wright@example.edu','434-555-0107',7,'Olivia','Wright',0,NULL,0,0,'2026-11-03 04:21:53.609995',1,NULL),(8,'ben_c','pbkdf2_sha256$mock$ben8','ben.carter@example.edu','434-555-0108',1,'Ben','Carter',0,NULL,0,0,'2026-11-03 04:21:53.609995',1,NULL),(10,'uva_books_superuser','pbkdf2_sha256$1000000$rZc3OAjVOvwSNhPC8ZBVTN$tFqRbRyWeim2jAeJTSPZ0z7KmxXffIWs4AZG7lAGmuA=','admin@example.com','3333333333',8,'Admin User','',1,'2026-11-08 18:57:05.757383',1,1,'2026-11-04 17:55:55.916492',1,NULL),(11,'andrew','!aQu8fgPMKLaCkyoUnwaX7pKdupSjE9lqCVu2AD6K','andrewliu190@gmail.com','7038950856',10,'Andrew','Liu',0,'2026-11-08 19:16:44.623086',0,0,'2026-11-04 23:45:03.519048',1,NULL);
/*!40000 ALTER TABLE `User` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `account_emailaddress`
--

DROP TABLE IF EXISTS `account_emailaddress`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `account_emailaddress` (
  `id` int NOT NULL AUTO_INCREMENT,
  `email` varchar(254) NOT NULL,
  `verified` tinyint(1) NOT NULL,
  `primary` tinyint(1) NOT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `account_emailaddress_user_id_email_987c8728_uniq` (`user_id`,`email`),
  KEY `account_emailaddress_email_03be32b2` (`email`),
  CONSTRAINT `account_emailaddress_user_id_2c513194_fk_User_user_id` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `account_emailaddress`
--

LOCK TABLES `account_emailaddress` WRITE;
/*!40000 ALTER TABLE `account_emailaddress` DISABLE KEYS */;
INSERT INTO `account_emailaddress` VALUES (1,'admin@example.com',0,0,10),(2,'andrewliu190@gmail.com',1,1,11);
/*!40000 ALTER TABLE `account_emailaddress` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `account_emailconfirmation`
--

DROP TABLE IF EXISTS `account_emailconfirmation`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `account_emailconfirmation` (
  `id` int NOT NULL AUTO_INCREMENT,
  `created` datetime(6) NOT NULL,
  `sent` datetime(6) DEFAULT NULL,
  `key` varchar(64) NOT NULL,
  `email_address_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `key` (`key`),
  KEY `account_emailconfirm_email_address_id_5b7f8c58_fk_account_e` (`email_address_id`),
  CONSTRAINT `account_emailconfirm_email_address_id_5b7f8c58_fk_account_e` FOREIGN KEY (`email_address_id`) REFERENCES `account_emailaddress` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `account_emailconfirmation`
--

LOCK TABLES `account_emailconfirmation` WRITE;
/*!40000 ALTER TABLE `account_emailconfirmation` DISABLE KEYS */;
/*!40000 ALTER TABLE `account_emailconfirmation` ENABLE KEYS */;
UNLOCK TABLES;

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
) ENGINE=InnoDB AUTO_INCREMENT=105 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_permission`
--

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',2,'add_permission'),(6,'Can change permission',2,'change_permission'),(7,'Can delete permission',2,'delete_permission'),(8,'Can view permission',2,'view_permission'),(9,'Can add group',3,'add_group'),(10,'Can change group',3,'change_group'),(11,'Can delete group',3,'delete_group'),(12,'Can view group',3,'view_group'),(13,'Can add content type',4,'add_contenttype'),(14,'Can change content type',4,'change_contenttype'),(15,'Can delete content type',4,'delete_contenttype'),(16,'Can view content type',4,'view_contenttype'),(17,'Can add session',5,'add_session'),(18,'Can change session',5,'change_session'),(19,'Can delete session',5,'delete_session'),(20,'Can view session',5,'view_session'),(21,'Can add address',6,'add_address'),(22,'Can change address',6,'change_address'),(23,'Can delete address',6,'delete_address'),(24,'Can view address',6,'view_address'),(25,'Can add user',7,'add_user'),(26,'Can change user',7,'change_user'),(27,'Can delete user',7,'delete_user'),(28,'Can view user',7,'view_user'),(29,'Can add material',8,'add_material'),(30,'Can change material',8,'change_material'),(31,'Can delete material',8,'delete_material'),(32,'Can view material',8,'view_material'),(33,'Can add book',9,'add_book'),(34,'Can change book',9,'change_book'),(35,'Can delete book',9,'delete_book'),(36,'Can view book',9,'view_book'),(37,'Can add author',10,'add_author'),(38,'Can change author',10,'change_author'),(39,'Can delete author',10,'delete_author'),(40,'Can view author',10,'view_author'),(41,'Can add author book',11,'add_authorbook'),(42,'Can change author book',11,'change_authorbook'),(43,'Can delete author book',11,'delete_authorbook'),(44,'Can view author book',11,'view_authorbook'),(45,'Can add department',12,'add_department'),(46,'Can change department',12,'change_department'),(47,'Can delete department',12,'delete_department'),(48,'Can view department',12,'view_department'),(49,'Can add course name',13,'add_coursename'),(50,'Can change course name',13,'change_coursename'),(51,'Can delete course name',13,'delete_coursename'),(52,'Can view course name',13,'view_coursename'),(53,'Can add course',14,'add_course'),(54,'Can change course',14,'change_course'),(55,'Can delete course',14,'delete_course'),(56,'Can view course',14,'view_course'),(57,'Can add course material',15,'add_coursematerial'),(58,'Can change course material',15,'change_coursematerial'),(59,'Can delete course material',15,'delete_coursematerial'),(60,'Can view course material',15,'view_coursematerial'),(61,'Can add listing',16,'add_listing'),(62,'Can change listing',16,'change_listing'),(63,'Can delete listing',16,'delete_listing'),(64,'Can view listing',16,'view_listing'),(65,'Can add cart',17,'add_cart'),(66,'Can change cart',17,'change_cart'),(67,'Can delete cart',17,'delete_cart'),(68,'Can view cart',17,'view_cart'),(69,'Can add cart listing',18,'add_cartlisting'),(70,'Can change cart listing',18,'change_cartlisting'),(71,'Can delete cart listing',18,'delete_cartlisting'),(72,'Can view cart listing',18,'view_cartlisting'),(73,'Can add transaction',19,'add_transaction'),(74,'Can change transaction',19,'change_transaction'),(75,'Can delete transaction',19,'delete_transaction'),(76,'Can view transaction',19,'view_transaction'),(77,'Can add message',20,'add_message'),(78,'Can change message',20,'change_message'),(79,'Can delete message',20,'delete_message'),(80,'Can view message',20,'view_message'),(81,'Can add site',21,'add_site'),(82,'Can change site',21,'change_site'),(83,'Can delete site',21,'delete_site'),(84,'Can view site',21,'view_site'),(85,'Can add email address',22,'add_emailaddress'),(86,'Can change email address',22,'change_emailaddress'),(87,'Can delete email address',22,'delete_emailaddress'),(88,'Can view email address',22,'view_emailaddress'),(89,'Can add email confirmation',23,'add_emailconfirmation'),(90,'Can change email confirmation',23,'change_emailconfirmation'),(91,'Can delete email confirmation',23,'delete_emailconfirmation'),(92,'Can view email confirmation',23,'view_emailconfirmation'),(93,'Can add social account',24,'add_socialaccount'),(94,'Can change social account',24,'change_socialaccount'),(95,'Can delete social account',24,'delete_socialaccount'),(96,'Can view social account',24,'view_socialaccount'),(97,'Can add social application',25,'add_socialapp'),(98,'Can change social application',25,'change_socialapp'),(99,'Can delete social application',25,'delete_socialapp'),(100,'Can view social application',25,'view_socialapp'),(101,'Can add social application token',26,'add_socialtoken'),(102,'Can change social application token',26,'change_socialtoken'),(103,'Can delete social application token',26,'delete_socialtoken'),(104,'Can view social application token',26,'view_socialtoken');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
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
  KEY `django_admin_log_user_id_c564eba6_fk_User_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_User_user_id` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`),
  CONSTRAINT `django_admin_log_chk_1` CHECK ((`action_flag` >= 0))
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_admin_log`
--

LOCK TABLES `django_admin_log` WRITE;
/*!40000 ALTER TABLE `django_admin_log` DISABLE KEYS */;
INSERT INTO `django_admin_log` VALUES (1,'2026-11-04 17:58:39.707275','1','127.0.0.1:8000',2,'[{\"changed\": {\"fields\": [\"Display name\"]}}]',21,10),(2,'2026-11-04 17:59:51.212176','1','Google OAuth',1,'[{\"added\": {}}]',25,10),(3,'2026-11-04 23:28:38.794590','1','Google OAuth',3,'',25,10);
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
) ENGINE=InnoDB AUTO_INCREMENT=27 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_content_type`
--

LOCK TABLES `django_content_type` WRITE;
/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES (22,'account','emailaddress'),(23,'account','emailconfirmation'),(6,'accounts','address'),(7,'accounts','user'),(1,'admin','logentry'),(3,'auth','group'),(2,'auth','permission'),(10,'catalog','author'),(11,'catalog','authorbook'),(9,'catalog','book'),(14,'catalog','course'),(15,'catalog','coursematerial'),(13,'catalog','coursename'),(12,'catalog','department'),(8,'catalog','material'),(4,'contenttypes','contenttype'),(17,'marketplace','cart'),(18,'marketplace','cartlisting'),(16,'marketplace','listing'),(19,'marketplace','transaction'),(20,'messaging','message'),(5,'sessions','session'),(21,'sites','site'),(24,'socialaccount','socialaccount'),(25,'socialaccount','socialapp'),(26,'socialaccount','socialtoken');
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
) ENGINE=InnoDB AUTO_INCREMENT=36 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_migrations`
--

LOCK TABLES `django_migrations` WRITE;
/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES (1,'account','0001_initial','2026-11-04 17:37:10.074428'),(2,'account','0002_email_max_length','2026-11-04 17:37:10.157442'),(3,'account','0003_alter_emailaddress_create_unique_verified_email','2026-11-04 17:37:10.252959'),(4,'account','0004_alter_emailaddress_drop_unique_email','2026-11-04 17:37:10.487598'),(5,'account','0005_emailaddress_idx_upper_email','2026-11-04 17:37:10.574104'),(6,'account','0006_emailaddress_lower','2026-11-04 17:37:10.725605'),(7,'account','0007_emailaddress_idx_email','2026-11-04 17:37:10.869135'),(8,'account','0008_emailaddress_unique_primary_email_fixup','2026-11-04 17:37:11.035136'),(9,'account','0009_emailaddress_unique_primary_email','2026-11-04 17:37:11.065168'),(10,'contenttypes','0001_initial','2026-11-04 17:37:11.207532'),(11,'admin','0001_initial','2026-11-04 17:37:11.611741'),(12,'admin','0002_logentry_remove_auto_add','2026-11-04 17:37:11.644585'),(13,'admin','0003_logentry_add_action_flag_choices','2026-11-04 17:37:11.679049'),(14,'contenttypes','0002_remove_content_type_name','2026-11-04 17:37:11.982494'),(15,'auth','0001_initial','2026-11-04 17:37:12.757273'),(16,'auth','0002_alter_permission_name_max_length','2026-11-04 17:37:12.957415'),(17,'auth','0003_alter_user_email_max_length','2026-11-04 17:37:12.990522'),(18,'auth','0004_alter_user_username_opts','2026-11-04 17:37:13.022384'),(19,'auth','0005_alter_user_last_login_null','2026-11-04 17:37:13.053590'),(20,'auth','0006_require_contenttypes_0002','2026-11-04 17:37:13.083269'),(21,'auth','0007_alter_validators_add_error_messages','2026-11-04 17:37:13.136810'),(22,'auth','0008_alter_user_username_max_length','2026-11-04 17:37:13.168960'),(23,'auth','0009_alter_user_last_name_max_length','2026-11-04 17:37:13.207593'),(24,'auth','0010_alter_group_name_max_length','2026-11-04 17:37:13.280889'),(25,'auth','0011_update_proxy_permissions','2026-11-04 17:37:13.388142'),(26,'auth','0012_alter_user_first_name_max_length','2026-11-04 17:37:13.418460'),(27,'sessions','0001_initial','2026-11-04 17:37:13.574401'),(28,'sites','0001_initial','2026-11-04 17:37:13.659733'),(29,'sites','0002_alter_domain_unique','2026-11-04 17:37:13.738875'),(30,'socialaccount','0001_initial','2026-11-04 17:37:14.945406'),(31,'socialaccount','0002_token_max_lengths','2026-11-04 17:37:15.156071'),(32,'socialaccount','0003_extra_data_default_dict','2026-11-04 17:37:15.192044'),(33,'socialaccount','0004_app_provider_id_settings','2026-11-04 17:37:15.675034'),(34,'socialaccount','0005_socialtoken_nullable_app','2026-11-04 17:37:16.147997'),(35,'socialaccount','0006_alter_socialaccount_extra_data','2026-11-04 17:37:16.319455');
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
INSERT INTO `django_session` VALUES ('n4bu2u7iok3v042hsavdmyj5czytk1qi','.eJyFj8tugzAQRf_F6wjN-IFtdu1vVBUyfgSrFFexyQbl32MIXdBNd9aZe8-MV5KTjWYy1qZlLn0upvhMuvVxIb_MLGX0c4nWlJjm_tuXMbma-VjJ6026s4XUbiEdSs2xFRx4wwXVGtSF_NzSPTp_q5VrStfJ1-wSNwOCEqgY51pQzgBF21JKHp__3dEvedchVtWe2Un_kv6Bg7Ffft4mZpo23BzyZs8c49y8nVa9H62TajR53Da0QIV0kungeBsoSiYHFuQAUgnPBgyOcbQOUELFVCkFgVLgoFGaUH_4BI5YfwA:1xQ8Ng:YEnX4v6Uj_8trvwMIV2Cm54Z4sSJu7-EbJqLHKsjFZA','2026-11-22 19:16:44.648612'),('ucy8yf07zzmcagavvmitea2sbobw1bfz','.eJyFj8tugzAQRf_F6wh5Zmxs2LW_UVXI-BFQKa5ikw3Kv8cQuqCb7qwz954ZryxFO5rJWBuXOXcpm-wTa9fHhf0ys-TBz3m0Jo9x7r59HqIrmY-Vvd6sPVtY6WbWgmqoIdKIFRBJXeOF_dzifXT-VirXGK-TL9ll3AzAtQRNQjQSBXGQdY3IHp__3dEtadcBFNWe2Un3kv6BvbFfft4mZpo2XB3yas8c41S9nVa9H62TajBp2DbUHKVyiprgRB0QFKmeguq50tJTD8GRAOs4KF4waq15QOSCN6BMKD98AotAfv0:1xPA8U:yKis3eAfXzW2TUP4JlFFzRcMOil76AAua4uzLYk0Ecw','2026-11-20 02:57:02.169637');
/*!40000 ALTER TABLE `django_session` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_site`
--

DROP TABLE IF EXISTS `django_site`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_site` (
  `id` int NOT NULL AUTO_INCREMENT,
  `domain` varchar(100) NOT NULL,
  `name` varchar(50) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_site_domain_a2e37b91_uniq` (`domain`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_site`
--

LOCK TABLES `django_site` WRITE;
/*!40000 ALTER TABLE `django_site` DISABLE KEYS */;
INSERT INTO `django_site` VALUES (1,'127.0.0.1:8000','UVA Books Local');
/*!40000 ALTER TABLE `django_site` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `socialaccount_socialaccount`
--

DROP TABLE IF EXISTS `socialaccount_socialaccount`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `socialaccount_socialaccount` (
  `id` int NOT NULL AUTO_INCREMENT,
  `provider` varchar(200) NOT NULL,
  `uid` varchar(191) NOT NULL,
  `last_login` datetime(6) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  `extra_data` json NOT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `socialaccount_socialaccount_provider_uid_fc810c6e_uniq` (`provider`,`uid`),
  KEY `socialaccount_socialaccount_user_id_8146e70c_fk_User_user_id` (`user_id`),
  CONSTRAINT `socialaccount_socialaccount_user_id_8146e70c_fk_User_user_id` FOREIGN KEY (`user_id`) REFERENCES `User` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `socialaccount_socialaccount`
--

LOCK TABLES `socialaccount_socialaccount` WRITE;
/*!40000 ALTER TABLE `socialaccount_socialaccount` DISABLE KEYS */;
INSERT INTO `socialaccount_socialaccount` VALUES (1,'google','108518344952430156622','2026-11-08 19:16:44.407829','2026-11-04 23:45:03.804172','{\"aud\": \"817507673691-v5t2sfc48g726gsspbsde1uodqu7qg2l.apps.googleusercontent.com\", \"azp\": \"817507673691-v5t2sfc48g726gsspbsde1uodqu7qg2l.apps.googleusercontent.com\", \"exp\": 1794169005, \"iat\": 1794165405, \"iss\": \"https://accounts.google.com\", \"sub\": \"108518344952430156622\", \"name\": \"Andrew Liu\", \"email\": \"andrewliu190@gmail.com\", \"at_hash\": \"30h4RsvkFEpoh5EfYD5RuQ\", \"picture\": \"https://lh3.googleusercontent.com/a/ACg8ocLpgN_g8pE21e9YYEctgX8gge69fFLhV-DQHgzcXSxLLXIiAzAP=s96-c\", \"given_name\": \"Andrew\", \"family_name\": \"Liu\", \"email_verified\": true}',11);
/*!40000 ALTER TABLE `socialaccount_socialaccount` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `socialaccount_socialapp`
--

DROP TABLE IF EXISTS `socialaccount_socialapp`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `socialaccount_socialapp` (
  `id` int NOT NULL AUTO_INCREMENT,
  `provider` varchar(30) NOT NULL,
  `name` varchar(40) NOT NULL,
  `client_id` varchar(191) NOT NULL,
  `secret` varchar(191) NOT NULL,
  `key` varchar(191) NOT NULL,
  `provider_id` varchar(200) NOT NULL,
  `settings` json NOT NULL DEFAULT (_utf8mb4'{}'),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `socialaccount_socialapp`
--

LOCK TABLES `socialaccount_socialapp` WRITE;
/*!40000 ALTER TABLE `socialaccount_socialapp` DISABLE KEYS */;
/*!40000 ALTER TABLE `socialaccount_socialapp` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `socialaccount_socialapp_sites`
--

DROP TABLE IF EXISTS `socialaccount_socialapp_sites`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `socialaccount_socialapp_sites` (
  `id` int NOT NULL AUTO_INCREMENT,
  `socialapp_id` int NOT NULL,
  `site_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `socialaccount_socialapp_sites_socialapp_id_site_id_71a9a768_uniq` (`socialapp_id`,`site_id`),
  KEY `socialaccount_socialapp_sites_site_id_2579dee5_fk_django_site_id` (`site_id`),
  CONSTRAINT `socialaccount_social_socialapp_id_97fb6e7d_fk_socialacc` FOREIGN KEY (`socialapp_id`) REFERENCES `socialaccount_socialapp` (`id`),
  CONSTRAINT `socialaccount_socialapp_sites_site_id_2579dee5_fk_django_site_id` FOREIGN KEY (`site_id`) REFERENCES `django_site` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `socialaccount_socialapp_sites`
--

LOCK TABLES `socialaccount_socialapp_sites` WRITE;
/*!40000 ALTER TABLE `socialaccount_socialapp_sites` DISABLE KEYS */;
/*!40000 ALTER TABLE `socialaccount_socialapp_sites` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `socialaccount_socialtoken`
--

DROP TABLE IF EXISTS `socialaccount_socialtoken`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `socialaccount_socialtoken` (
  `id` int NOT NULL AUTO_INCREMENT,
  `token` longtext NOT NULL,
  `token_secret` longtext NOT NULL,
  `expires_at` datetime(6) DEFAULT NULL,
  `account_id` int NOT NULL,
  `app_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `socialaccount_socialtoken_app_id_account_id_fca4e0ac_uniq` (`app_id`,`account_id`),
  KEY `socialaccount_social_account_id_951f210e_fk_socialacc` (`account_id`),
  CONSTRAINT `socialaccount_social_account_id_951f210e_fk_socialacc` FOREIGN KEY (`account_id`) REFERENCES `socialaccount_socialaccount` (`id`),
  CONSTRAINT `socialaccount_social_app_id_636a42d7_fk_socialacc` FOREIGN KEY (`app_id`) REFERENCES `socialaccount_socialapp` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `socialaccount_socialtoken`
--

LOCK TABLES `socialaccount_socialtoken` WRITE;
/*!40000 ALTER TABLE `socialaccount_socialtoken` DISABLE KEYS */;
/*!40000 ALTER TABLE `socialaccount_socialtoken` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-11-08 19:34:39
