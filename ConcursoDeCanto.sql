CREATE DATABASE ConcursoDeanto;
GO

USE ConcursoDeanto;
GO

CREATE TABLE Participante(
IdParticipante INT IDENTITY(1,1) NOT NULL,
NombreParticpante VARCHAR(100) NOT NULL,
Promedio DECIMAL(4,2) DEFAULT 0,
YaCanto BIT DEFAULT 0,
CONSTRAINT PK_Participante PRIMARY KEY(IdParticipante)
);
GO

CREATE TABLE Juez(
IdJuez INT IDENTITY(1,1) NOT NULL,
NombreJuez VARCHAR(100) NOT NULL,
CONSTRAINT PK_Juez PRIMARY KEY(IdJuez)
);
GO

CREATE TABLE Votos(
IdVotos INT IDENTITY(1,1) NOT NULL,
IdParticipante INT NULL,
IdJuez INT NOT NULL,
Nota DECIMAL(4,2) NOT NULL,
CONSTRAINT FK_Participantes_Votos FOREIGN KEY(IdParticipante) REFERENCES Participante(IdParticipante),
CONSTRAINT FK_Juez_Votos FOREIGN KEY(IdJuez) REFERENCES Juez(IdJuez)
);
GO

INSERT INTO Juez(NombreJuez) VALUES
('Raquel Vargas'),
('José Peña'),
('Sofía Portilo');

INSERT INTO Participante(NombreParticpante) VALUES
('Yandel'),
('Don Omar'),
('Ozuna'),
('Plan B');

ALTER TABLE Participante
ADD Nota1 DECIMAL(4,2) DEFAULT 0,
    Nota2 DECIMAL(4,2) DEFAULT 0,
    Nota3 DECIMAL(4,2) DEFAULT 0,
    SumaTotal DECIMAL(5,2) DEFAULT 0;

ALTER TABLE Participante
ADD NumeroGala INT DEFAULT 1;

UPDATE Participante SET Nota1 = 0, Nota2 = 0, Nota3 = 0, SumaTotal = 0 WHERE Nota1 IS NULL;

UPDATE Participante SET NumeroGala = 1 WHERE NumeroGala IS NULL;

ALTER TABLE Participante ADD NotasExtra NVARCHAR(MAX) NULL;

SELECT * FROM Participante
SELECT * FROM Juez
TRUNCATE TABLE Participante