from nicegui import ui
import random
from datetime import datetime, date, timedelta

# ============================================================
# 1. DATA GENERATION FUNCTIONS (unchanged except manual history)
# ============================================================

def generate_dummy_reading(is_manual: bool = False) -> dict:
    """
    Creates ONE fake sensor reading.
    If is_manual=True, generates a distinct image for manual readings.
    """
    now = datetime.now()
    
    if is_manual:
        # Manual reading - purple theme
        image_url = f'https://placehold.co/400x300/6c2bd9/ffffff?text=Manual+{now.strftime("%H:%M")}'
    else:
        # Auto reading - green theme with time
        hour = now.hour
        if 6 <= hour < 12:
            bg = 'f5e6d3'  # morning
        elif 12 <= hour < 18:
            bg = 'd4e8f5'  # afternoon
        else:
            bg = '2d2d2d'  # night
        image_url = f'https://placehold.co/400x300/{bg}/2f7d4f?text=Plant+{now.strftime("%H:%M")}'
    
    reading = {
        'timestamp': now,
        'soil_moisture_pct': round(random.uniform(20, 80), 1),
        'temperature_c': round(random.uniform(18, 34), 1),
        'humidity_pct': round(random.uniform(30, 90), 1),
        'lux': round(random.uniform(50, 1200), 0),
        'greenness_pct': round(random.uniform(40, 95), 1),
        'ndvi_index': round(random.uniform(0.2, 0.9), 2),
        'leaf_temp_diff_c': round(random.uniform(-2, 5), 1),
        'image_url': image_url,
        'is_manual': is_manual,
    }
    return reading

def generate_dummy_disease() -> dict | None:
    """Simulates the output of your trained AI disease-detection model."""
    is_healthy = random.random() < 0.6
    if is_healthy:
        return None

    fake_diseases = [
        {
            'name': 'Early Blight',
            'confidence_pct': round(random.uniform(70, 98), 1),
            'remedy': ('Remove and dispose of affected leaves. Apply a copper-based '
                       'fungicide. Improve air circulation around the plant and avoid '
                       'watering the leaves directly - water at the base instead.'),
        },
        {
            'name': 'Powdery Mildew',
            'confidence_pct': round(random.uniform(70, 98), 1),
            'remedy': ('Increase spacing/airflow between plants. Spray a diluted milk '
                       'or baking-soda solution weekly. Avoid overhead watering, '
                       'especially in the evening.'),
        },
        {
            'name': 'Nutrient Deficiency (Nitrogen)',
            'confidence_pct': round(random.uniform(70, 98), 1),
            'remedy': ('Apply a balanced, nitrogen-rich fertilizer. Check soil pH - '
                       'nutrients are hard to absorb if pH is too high or too low.'),
        },
    ]
    return random.choice(fake_diseases)

def generate_timeline_for_date(chosen_date: date) -> list[dict]:
    """Returns 48 individual readings (every 30 mins) for a given date."""
    random.seed(chosen_date.toordinal())
    rows = []
    start = datetime.combine(chosen_date, datetime.min.time())
    for step in range(48):
        moment = start + timedelta(minutes=30 * step)
        # Generate a different placeholder color based on time of day
        hour = moment.hour
        if 6 <= hour < 12:
            bg = 'f5e6d3'  # morning - warm
        elif 12 <= hour < 18:
            bg = 'd4e8f5'  # afternoon - blue
        else:
            bg = '2d2d2d'  # night - dark
        
        rows.append({
            'time': moment.strftime('%H:%M'),
            'soil_moisture_pct': round(random.uniform(20, 80), 1),
            'temperature_c': round(random.uniform(18, 34), 1),
            'humidity_pct': round(random.uniform(30, 90), 1),
            'lux': round(random.uniform(0, 1200), 0),
            'greenness_pct': round(random.uniform(40, 95), 1),
            # NEW: placeholder image with different colors per time slot
            'image_url': f'https://placehold.co/400x300/{bg}/2f7d4f?text=Plant+{moment.strftime("%H:%M")}',
        })
    random.seed()
    return rows

# ============================================================
# 2. APP STATE (with manual history tracking)
# ============================================================

app_state = {
    'current_reading': generate_dummy_reading(),
    'disease': generate_dummy_disease(),
    'selected_date': date.today(),
    'manual_readings': [],  # NEW: stores all manually taken readings
}

# ============================================================
# 3. UI PANELS
# ============================================================

@ui.refreshable
def live_readings_panel():
    """Top panel: latest photo + all current sensor values + manual badge."""
    reading = app_state['current_reading']
 
    with ui.card().classes('w-full border-2 border-green-300'):  # added border for emphasis
        with ui.row().classes('w-full items-center justify-between'):
            ui.label('📡 Live Readings').classes('text-xl font-bold')
            
            # NEW: Show "Manual" badge if this reading was manually taken
            if reading.get('is_manual', False):
                ui.label('🔴 MANUAL READING').classes('text-sm font-bold text-red-600 bg-red-100 px-3 py-1 rounded-full')
            else:
                ui.label('🟢 Auto Reading').classes('text-sm text-gray-500')
 
        ui.label(f"Last updated: {reading['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}") \
            .classes('text-sm text-gray-500')
 
        with ui.row().classes('w-full items-start gap-6'):
            with ui.column():
                ui.image(reading['image_url']).classes('w-72 rounded-lg')
                ui.label('Latest capture').classes('text-center text-sm text-gray-500 w-full')
 
            with ui.grid(columns=3).classes('flex-1 gap-4'):
                stat_card('Soil Moisture', f"{reading['soil_moisture_pct']} %", 'water_drop')
                stat_card('Temperature', f"{reading['temperature_c']} °C", 'thermostat')
                stat_card('Humidity', f"{reading['humidity_pct']} %", 'humidity_mid')
                stat_card('Light (Lux)', f"{reading['lux']} lx", 'wb_sunny')
                stat_card('Green-ness', f"{reading['greenness_pct']} %", 'eco')
                stat_card('NDVI Index', f"{reading['ndvi_index']}", 'grass')
                stat_card('Leaf-Air ΔT', f"{reading['leaf_temp_diff_c']} °C", 'device_thermostat')

def stat_card(title: str, value: str, icon_name: str):
    """Small reusable stat card."""
    with ui.card().classes('items-center p-3'):
        ui.icon(icon_name).classes('text-3xl text-green-700')
        ui.label(title).classes('text-xs text-gray-500')
        ui.label(value).classes('text-lg font-semibold')

@ui.refreshable
def disease_panel():
    """Middle panel: disease alert box."""
    disease = app_state['disease']
 
    with ui.card().classes('w-full'):
        ui.label('🦠 Disease Detection').classes('text-xl font-bold')
 
        if disease is None:
            with ui.row().classes('items-center gap-2'):
                ui.icon('check_circle').classes('text-green-600 text-2xl')
                ui.label('No disease detected - plant appears healthy.').classes('text-green-700')
        else:
            with ui.row().classes('items-center gap-2'):
                ui.icon('warning').classes('text-red-600 text-2xl')
                ui.label(f"{disease['name']} detected ({disease['confidence_pct']}% confidence)") \
                    .classes('text-red-700 font-semibold')
 
            with ui.dialog() as remedy_dialog, ui.card():
                ui.label(f"Remedy for {disease['name']}").classes('text-lg font-bold')
                ui.label(disease['remedy']).classes('w-96')
                ui.button('Close', on_click=remedy_dialog.close)
 
            ui.button('View Remedies', icon='medical_services', on_click=remedy_dialog.open)

@ui.refreshable
def timeline_panel():
    """Bottom-left panel: date picker + 4-hour slot filter + readings as cards with image buttons."""
    with ui.card().classes('w-full'):
        ui.label('📅 History Timeline (30-min readings)').classes('text-xl font-bold')
 
        # --- date picker ---
        with ui.input('Select date', value=app_state['selected_date'].isoformat()) as date_box:
            with ui.menu() as date_menu:
                def on_date_picked(e):
                    app_state['selected_date'] = date.fromisoformat(e.value)
                    date_box.value = e.value
                    date_menu.close()
                    timeline_panel.refresh()
                ui.date(value=app_state['selected_date'].isoformat(), on_change=on_date_picked)
            date_box.on('click', date_menu.open)
 
        # --- Generate all readings for the day ---
        all_day_rows = generate_timeline_for_date(app_state['selected_date'])
 
        # --- Slot options ---
        slot_options = ['All']
        for hour in [0, 4, 8, 12, 16, 20]:
            slot_options.append(f"{hour:02d}:00 - {hour+3:02d}:59")
 
        def filter_rows_by_slot(rows, slot_label):
            if slot_label == 'All':
                return rows
            try:
                start_hour = int(slot_label.split(':')[0])
            except (ValueError, AttributeError):
                return rows
            end_hour = start_hour + 3
            filtered = []
            for row in rows:
                hour = int(row['time'].split(':')[0])
                if start_hour <= hour <= end_hour:
                    filtered.append(row)
            return filtered
 
        def on_slot_change(e):
            new_value = e.value if hasattr(e, 'value') else e
            app_state['selected_slot'] = new_value
            timeline_panel.refresh()
 
        if 'selected_slot' not in app_state:
            app_state['selected_slot'] = 'All'
 
        with ui.row().classes('w-full items-center gap-4 mt-2'):
            ui.label('Filter by 4-hour slot:').classes('font-semibold')
            ui.select(
                options=slot_options,
                value=app_state['selected_slot'],
                on_change=on_slot_change
            ).classes('w-48')
 
        # --- Filter the data ---
        filtered_rows = filter_rows_by_slot(all_day_rows, app_state['selected_slot'])
 
        # --- Show average ---
        if filtered_rows:
            avg_soil = round(sum(r['soil_moisture_pct'] for r in filtered_rows) / len(filtered_rows), 1)
            avg_temp = round(sum(r['temperature_c'] for r in filtered_rows) / len(filtered_rows), 1)
            avg_humidity = round(sum(r['humidity_pct'] for r in filtered_rows) / len(filtered_rows), 1)
            avg_lux = round(sum(r['lux'] for r in filtered_rows) / len(filtered_rows), 0)
            avg_greenness = round(sum(r['greenness_pct'] for r in filtered_rows) / len(filtered_rows), 1)
            
            slot_label = app_state['selected_slot']
            title = f"Daily Average ({len(filtered_rows)} readings)" if slot_label == 'All' else f"Average for {slot_label} ({len(filtered_rows)} readings)"
            
            with ui.card().classes('w-full bg-blue-50 border border-blue-200 p-3 mt-2'):
                ui.label(f"📊 {title}").classes('font-bold')
                with ui.row().classes('gap-6 flex-wrap'):
                    ui.label(f"Soil: {avg_soil}%").classes('text-sm')
                    ui.label(f"Temp: {avg_temp}°C").classes('text-sm')
                    ui.label(f"Humidity: {avg_humidity}%").classes('text-sm')
                    ui.label(f"Lux: {avg_lux} lx").classes('text-sm')
                    ui.label(f"Green: {avg_greenness}%").classes('text-sm')
 
            # --- Display each reading as a card with image button ---
            ui.label(f'Showing {len(filtered_rows)} readings:').classes('text-sm text-gray-500 mt-2')
            
            with ui.row().classes('w-full gap-2 flex-wrap max-h-96 overflow-y-auto'):
                for row in filtered_rows[::-1]:  # latest first
                    with ui.card().classes('p-2 w-48 border border-gray-200'):
                        with ui.row().classes('w-full justify-between items-center'):
                            ui.label(row['time']).classes('font-bold')
                            # Image dialog for this row
                            with ui.dialog() as img_dialog, ui.card():
                                with ui.column().classes('items-center'):
                                    ui.image(row['image_url']).classes('w-full max-w-lg rounded-lg')
                                    ui.label(f"Plant photo at {row['time']} on {app_state['selected_date'].strftime('%Y-%m-%d')}") \
                                        .classes('text-sm text-gray-500 mt-2')
                                    ui.button('Close', on_click=img_dialog.close).props('outline')
                            ui.button('📷', on_click=img_dialog.open).props('flat dense').classes('text-green-700 text-xs')
                        
                        ui.label(f"Soil: {row['soil_moisture_pct']}%").classes('text-xs')
                        ui.label(f"Temp: {row['temperature_c']}°C").classes('text-xs')
                        ui.label(f"Humidity: {row['humidity_pct']}%").classes('text-xs')
                        ui.label(f"Green: {row['greenness_pct']}%").classes('text-xs')
        else:
            ui.label('No readings for this time slot.').classes('text-gray-400 italic mt-2')

@ui.refreshable
def chart_panel():
    """Bottom-right panel: bar chart of current sensor values."""
    reading = app_state['current_reading']
 
    with ui.card().classes('w-full'):
        ui.label('📊 Current Readings - Bar Chart').classes('text-xl font-bold')
        ui.label('(Units differ per bar - quick visual comparison)') \
            .classes('text-xs text-gray-500')
 
        ui.echart({
            'xAxis': {
                'type': 'category',
                'data': ['Soil Moist.%', 'Temp °C', 'Humidity %', 'Lux', 'Green %'],
            },
            'yAxis': {'type': 'value'},
            'series': [{
                'type': 'bar',
                'data': [
                    reading['soil_moisture_pct'],
                    reading['temperature_c'],
                    reading['humidity_pct'],
                    reading['lux'],
                    reading['greenness_pct'],
                ],
                'itemStyle': {'color': '#2f7d4f'},
            }],
        }).classes('w-full h-64')

# ============================================================
# 4. NEW: Manual Readings History Panel
# ============================================================

@ui.refreshable
def manual_history_panel():
    """NEW panel showing all manually taken readings with images."""
    with ui.card().classes('w-full'):
        ui.label('📝 Manual Reading History').classes('text-xl font-bold')
        ui.label(f'Total manual readings: {len(app_state["manual_readings"])}').classes('text-sm text-gray-500')
        
        if not app_state['manual_readings']:
            ui.label('No manual readings taken yet.').classes('text-gray-400 italic')
        else:
            # Show latest 10 manual readings (most recent first)
            recent = app_state['manual_readings'][-10:][::-1]
            
            # Display as cards with images
            with ui.row().classes('w-full gap-4 flex-wrap max-h-96 overflow-y-auto'):
                for idx, reading in enumerate(recent):
                    with ui.card().classes('p-3 border border-blue-200 w-56'):
                        # --- Image section ---
                        with ui.row().classes('w-full justify-center'):
                            # Clickable image that opens in a dialog
                            with ui.dialog() as img_dialog, ui.card():
                                with ui.column().classes('items-center'):
                                    ui.image(reading['image_url']).classes('w-full max-w-lg rounded-lg')
                                    ui.label(f"Manual reading at {reading['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}") \
                                        .classes('text-sm text-gray-500 mt-2')
                                    ui.button('Close', on_click=img_dialog.close).props('outline')
                            
                            # Thumbnail image (clickable)
                            ui.image(reading['image_url']).classes('w-full h-32 object-cover rounded-lg cursor-pointer') \
                                .on('click', img_dialog.open)
                        
                        # --- Reading data ---
                        ui.label(f"#{len(recent) - idx}").classes('text-xs text-gray-400')
                        ui.label(reading['timestamp'].strftime('%H:%M:%S')).classes('font-bold')
                        ui.label(f"Soil: {reading['soil_moisture_pct']}%").classes('text-sm')
                        ui.label(f"Temp: {reading['temperature_c']}°C").classes('text-sm')
                        ui.label(f"Humidity: {reading['humidity_pct']}%").classes('text-sm')
                        ui.label(f"Green: {reading['greenness_pct']}%").classes('text-sm')
                        
                        # Optional: View full size button
                        ui.button('🔍 View Full Size', on_click=img_dialog.open).props('flat dense').classes('text-blue-600 text-xs mt-1')
            
            # Option to clear history
            def clear_history():
                app_state['manual_readings'] = []
                manual_history_panel.refresh()
                ui.notify('Manual history cleared.', type='warning')
            
            ui.button('Clear History', icon='delete', on_click=clear_history).classes('mt-2').props('outline color=negative')

# ============================================================
# 5. ACTION FUNCTIONS (modified to track manual readings)
# ============================================================

def take_reading_now():
    """Manually forces ONE new reading with a manual image."""
    new_reading = generate_dummy_reading(is_manual=True)  # Pass the flag
    
    # Store in manual history
    app_state['manual_readings'].append(new_reading)
    
    # Also set as current reading
    app_state['current_reading'] = new_reading
    app_state['disease'] = generate_dummy_disease()
    
    # Refresh all panels
    live_readings_panel.refresh()
    disease_panel.refresh()
    chart_panel.refresh()
    manual_history_panel.refresh()
    
    ui.notify('✅ Manual reading taken with image!', type='positive')

def refresh_view_only():
    """Redraws all panels without generating new data."""
    live_readings_panel.refresh()
    disease_panel.refresh()
    timeline_panel.refresh()
    chart_panel.refresh()
    manual_history_panel.refresh()
    ui.notify('Dashboard view refreshed.', type='info')

def automatic_reading_tick():
    """Called by timer - auto readings (NOT marked as manual)."""
    new_reading = generate_dummy_reading(is_manual=False)  # Auto reading
    
    app_state['current_reading'] = new_reading
    app_state['disease'] = generate_dummy_disease()
    
    live_readings_panel.refresh()
    disease_panel.refresh()
    chart_panel.refresh()


# ============================================================
# 6. MAIN PAGE
# ============================================================

@ui.page('/')
def main_page():
    ui.label('🌱 PlantBOT Dashboard: Plant Health Monitoring System').classes('text-3xl font-bold q-mb-md')
 
    # --- manual control buttons row ---
    with ui.row().classes('gap-4 q-mb-md flex-wrap'):
        ui.button('📸 Take Manual Reading', icon='camera_alt', on_click=take_reading_now) \
            .props('color=primary') \
            .classes('bg-green-700 text-white')  # make it stand out
        ui.button('🔄 Refresh View', icon='refresh', on_click=refresh_view_only) \
            .props('outline color=primary')
 
    # --- top: live readings ---
    live_readings_panel()
 
    # --- middle: disease alert ---
    disease_panel()
 
    # --- bottom row: timeline (left) + chart (right) ---
    with ui.row().classes('w-full gap-4 items-start'):
        with ui.column().classes('flex-1'):
            timeline_panel()
        with ui.column().classes('flex-1'):
            chart_panel()
    
    # --- NEW: manual history at bottom ---
    manual_history_panel()
 
    # Auto timer: runs every 60 seconds
    ui.timer(interval=60, callback=automatic_reading_tick)

# ============================================================
# 7. RUN
# ============================================================

ui.run(title='PlantBOT Dashboard', port=8080)