CREATE TABLE users(id SERIAL PRIMARY KEY,name VARCHAR(120),email VARCHAR(180) UNIQUE,password_hash VARCHAR(255),role VARCHAR(30),active BOOLEAN);
CREATE TABLE junctions(id SERIAL PRIMARY KEY,code VARCHAR(20) UNIQUE,name VARCHAR(120),latitude DOUBLE PRECISION,longitude DOUBLE PRECISION,active BOOLEAN);
CREATE TABLE traffic_data(id SERIAL PRIMARY KEY,junction_id INT REFERENCES junctions(id),timestamp TIMESTAMP,vehicle_count INT,historical_traffic FLOAT,average_speed FLOAT,queue_length FLOAT,waiting_time FLOAT,congestion FLOAT,incident_status INT);
CREATE TABLE signals(id SERIAL PRIMARY KEY,junction_id INT UNIQUE REFERENCES junctions(id),north INT,south INT,east INT,west INT,cycle_length INT);
CREATE TABLE predictions(id SERIAL PRIMARY KEY,junction_id INT REFERENCES junctions(id),created_at TIMESTAMP,horizon_minutes INT,congestion FLOAT,confidence FLOAT);
CREATE TABLE incidents(id SERIAL PRIMARY KEY,junction_id INT REFERENCES junctions(id),incident_type VARCHAR(50),severity INT,description TEXT,status VARCHAR(30),assigned_to VARCHAR(120),created_at TIMESTAMP);
CREATE TABLE signal_changes(id SERIAL PRIMARY KEY,junction_id INT REFERENCES junctions(id),officer_id INT REFERENCES users(id),previous_timing JSONB,new_timing JSONB,expected_wait_reduction FLOAT,result VARCHAR(40),rollback_status VARCHAR(40),created_at TIMESTAMP);
CREATE TABLE audit_logs(id SERIAL PRIMARY KEY,user_id INT REFERENCES users(id),action VARCHAR(80),entity_type VARCHAR(50),entity_id INT,details TEXT,created_at TIMESTAMP);
