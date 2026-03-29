import { createTool } from '@mastra/core/tools';
import { readFileSync } from 'fs';
import { parse } from 'csv-parse/sync';
import * as path from 'path';
import { z } from 'zod';

interface Comic {
    id?: number;
    title: string;
    volume: string;
    writer: string;
    artist: string;
}

const QueryParamsSchema = z.object({
    title: z.string().optional().describe('Filter by comic title (partial match supported)'),
    volume: z.string().optional().describe('Filter by volume number (exact match)'),
    writer: z.string().optional().describe('Filter by writer name (partial match supported)'),
    artist: z.string().optional().describe('Filter by artist name (partial match supported)'),
    query: z.string().optional().describe('General search query that searches across all comic fields (title, writer, artist, volume)')
});

type QueryParams = z.infer<typeof QueryParamsSchema>;

const getCsvPath = (): string => {
    // Navigate to the root ComicsApp directory and find Comics.csv
    const currentDir = new URL('.', import.meta.url).pathname;
    const csvPath = path.join(currentDir, '../../../../../Comics.csv');
    return csvPath;
};

const loadComicsFromCsv = (): Comic[] => {
    try {
        const csvPath = getCsvPath();
        const fileContent = readFileSync(csvPath, 'utf-8');
        
        const records = parse(fileContent, {
            columns: true,
            skip_empty_lines: true,
        });

        return records.map((record: any, index: number) => ({
            id: index + 1,
            title: record.Title?.trim() || '',
            volume: record.Volume?.trim() || '',
            writer: record.Writer?.trim() || '',
            artist: record.Artist?.trim() || '',
        }));
    } catch (error) {
        console.error('Error loading comics from CSV:', error);
        return [];
    }
};

const filterComics = (comics: Comic[], params: QueryParams): Comic[] => {
    return comics.filter((comic) => {
        // If a general query is provided, search across all fields
        if (params.query) {
            const queryLower = params.query.toLowerCase();
            const matchesQuery =
                comic.title.toLowerCase().includes(queryLower) ||
                comic.writer.toLowerCase().includes(queryLower) ||
                comic.artist.toLowerCase().includes(queryLower) ||
                comic.volume.toLowerCase().includes(queryLower);
            if (!matchesQuery) return false;
        }

        // Filter by specific fields if provided
        if (params.title && !comic.title.toLowerCase().includes(params.title.toLowerCase())) {
            return false;
        }
        if (params.writer && !comic.writer.toLowerCase().includes(params.writer.toLowerCase())) {
            return false;
        }
        if (params.artist && !comic.artist.toLowerCase().includes(params.artist.toLowerCase())) {
            return false;
        }
        if (params.volume && comic.volume !== params.volume) {
            return false;
        }

        return true;
    });
};

export const comicTool = createTool({
    id: 'comic-tool',
    description: 'A tool for querying comic information from the Comics.csv file. Supports searching by title, writer, artist, or volume.',
    inputSchema: QueryParamsSchema,
    execute: async (input: QueryParams) => {
        // Load all comics from CSV
        const allComics = loadComicsFromCsv();

        if (allComics.length === 0) {
            return {
                success: false,
                message: 'No comics found in CSV file',
                results: []
            };
        }

        // Filter based on provided parameters
        const results = filterComics(allComics, input);

        return {
            success: true,
            message: `Found ${results.length} comic(s) matching your query`,
            results,
            totalComicsInDatabase: allComics.length
        };
    }
});