<?php

use Illuminate\Support\Facades\Artisan;

Artisan::command('platform:about', function () {
    $this->info('Customer Platform starter');
})->purpose('Display the starter application identity');
