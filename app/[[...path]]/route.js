import { handleRequest } from '../../backend/http.js';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';
export const maxDuration = 60;

export const GET = handleRequest;
export const HEAD = handleRequest;
export const POST = handleRequest;
export const DELETE = handleRequest;
