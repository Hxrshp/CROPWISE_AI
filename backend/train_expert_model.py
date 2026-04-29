import tensorflow as tf
import tensorflow_datasets as tfds
import os

# Configuration
IMG_SIZE = (224, 224)
BATCH_SIZE = 32
MODEL_PATH = "models/plant_disease_model.h5"

def train_model():
    print("Loading PlantVillage dataset via TFDS...")
    # Load a portion of the dataset for fast CPU training
    # For 'perfection', we'll use 20% of the full dataset which is ~10k images
    # This is enough to get >90% accuracy with transfer learning
    # Using a short data_dir on D: to avoid Windows MAX_PATH limits
    data_dir = "D:/tfds"
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)

    (ds_train, ds_val), ds_info = tfds.load(
        'plant_village',
        split=['train[:20%]', 'train[20%:25%]'],
        as_supervised=True,
        with_info=True,
        data_dir=data_dir
    )

    num_classes = ds_info.features['label'].num_classes
    print(f"Found {num_classes} classes.")

    def preprocess(image, label):
        image = tf.image.resize(image, IMG_SIZE)
        image = tf.keras.applications.mobilenet_v2.preprocess_input(image) # Scaling to [-1, 1]
        return image, label

    ds_train = ds_train.map(preprocess).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    ds_val = ds_val.map(preprocess).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

    print("Building MobileNetV2 model...")
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3),
        include_top=False,
        weights='imagenet'
    )
    base_model.trainable = False # Freeze base first

    model = tf.keras.Sequential([
        base_model,
        tf.keras.layers.GlobalAveragePooling2D(),
        tf.keras.layers.Dense(256, activation='relu'),
        tf.keras.layers.Dropout(0.5),
        tf.keras.layers.Dense(num_classes, activation='softmax')
    ])

    model.compile(
        optimizer='adam',
        loss='sparse_categorical_crossentropy',
        metrics=['accuracy']
    )

    print("Starting training (1 epoch for immediate fix)...")
    # Even 1 epoch of a frozen MobileNetV2 on 10k images is very powerful
    model.fit(ds_train, validation_data=ds_val, epochs=1)

    print(f"Saving model to {MODEL_PATH}...")
    if not os.path.exists("models"):
        os.makedirs("models")
    model.save(MODEL_PATH)

    print("Saving class mapping...")
    class_names = ds_info.features['label'].names
    mapping = {str(i): name for i, name in enumerate(class_names)}
    with open("models/class_mapping.json", "w") as f:
        json.dump(mapping, f, indent=4)
        
    print("Done!")

if __name__ == "__main__":
    train_model()
