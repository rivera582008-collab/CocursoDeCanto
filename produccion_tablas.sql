USE ConcursoDeanto;
GO

IF OBJECT_ID('dbo.FichasConcursantes', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FichasConcursantes (
        IdFicha INT IDENTITY(1,1) PRIMARY KEY,
        NombreArtistico NVARCHAR(120) NOT NULL UNIQUE,
        NombreReal NVARCHAR(150) NOT NULL,
        ArtistaImita NVARCHAR(150) NOT NULL,
        Telefono NVARCHAR(40) NULL,
        ContactoEmergencia NVARCHAR(160) NULL,
        NotasInternas NVARCHAR(MAX) NULL,
        FechaActualizacion DATETIME2 NOT NULL DEFAULT SYSDATETIME()
    );
END
GO

IF OBJECT_ID('dbo.RepertorioGala', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.RepertorioGala (
        IdRepertorio INT IDENTITY(1,1) PRIMARY KEY,
        NumeroGala INT NOT NULL,
        OrdenSalida INT NOT NULL,
        NombreArtistico NVARCHAR(120) NOT NULL,
        TituloCancion NVARCHAR(180) NOT NULL,
        ArtistaOriginal NVARCHAR(150) NOT NULL,
        TipoPista NVARCHAR(80) NULL,
        Tonalidad NVARCHAR(40) NULL,
        Microfono NVARCHAR(60) NULL,
        Estado NVARCHAR(25) NOT NULL DEFAULT N'Pendiente',
        CONSTRAINT CK_Repertorio_Estado CHECK (
            Estado IN (N'Pendiente', N'En escenario', N'Cantó')
        )
    );
END
GO

IF OBJECT_ID('dbo.HistorialSalidas', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.HistorialSalidas (
        IdSalida INT IDENTITY(1,1) PRIMARY KEY,
        NombreArtistico NVARCHAR(120) NOT NULL,
        NumeroGala INT NOT NULL,
        UltimoPromedio DECIMAL(4,2) NOT NULL,
        Motivo NVARCHAR(40) NOT NULL,
        Repechaje BIT NOT NULL DEFAULT 0,
        FechaRegistro DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
        CONSTRAINT CK_Salida_Motivo CHECK (
            Motivo IN (N'Eliminado por puntaje', N'Retiro', N'Descalificado')
        )
    );
END
GO

IF OBJECT_ID('dbo.EstadoGala', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.EstadoGala (
        Id INT PRIMARY KEY,
        EstadoJson NVARCHAR(MAX) NOT NULL,
        FechaActualizacion DATETIME2 NOT NULL DEFAULT SYSDATETIME()
    );
END
GO
