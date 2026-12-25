import { mount } from 'svelte';
import './app.css';
import App from './App.svelte';
import { initialLanguage } from './manager';

const preference = await initialLanguage();
mount(App, { target: document.getElementById('app')!, props: { preference } });
