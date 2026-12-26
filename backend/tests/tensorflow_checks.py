"""Run in a fresh interpreter to keep the TensorFlow and Triton runtimes isolated."""
import keras
import numpy as np
import tensorflow as tf


class TestTensorFlowCompatibility:
    """Test TensorFlow version and basic operations"""
    
    def test_tensorflow_version(self):
        """Verify TensorFlow version is compatible"""
        version = tf.__version__
        assert version.startswith('2.'), f"TensorFlow version {version} should be 2.x"
        print(f"✓ TensorFlow {version} detected")
    
    def test_tensorflow_tensor_creation(self):
        """Test basic tensor operations"""
        tensor = tf.constant([[1.0, 2.0], [3.0, 4.0]])
        assert tensor.shape == (2, 2)
        assert tensor.dtype == tf.float32
        print("✓ TensorFlow tensor creation OK")


    def test_keras_train_save_and_reload(self, tmp_path):
        """Check numerical parity across standalone Keras and tf.keras."""
        x = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
        y = np.array([[2.0], [-1.0]], dtype=np.float32)
        model = keras.Sequential([
            keras.Input(shape=(2,)),
            keras.layers.Dense(1, kernel_initializer="zeros", use_bias=False),
        ])
        model.compile(optimizer=keras.optimizers.SGD(learning_rate=0.1), loss="mse")
        loss = model.train_on_batch(x, y)
        assert np.isfinite(loss)
        expected = model(x, training=False).numpy()
        np.testing.assert_allclose(expected, y * 0.1, atol=1e-6)

        path = tmp_path / "synthetic.keras"
        model.save(path)
        loaded = tf.keras.models.load_model(path, compile=False, safe_mode=True)
        np.testing.assert_allclose(loaded(x, training=False).numpy(), expected, atol=1e-6)

    def test_tensorflow_numpy_interop(self):
        """Test TensorFlow <-> NumPy interoperability"""
        # TensorFlow to NumPy
        tensor = tf.constant([[1.0, 2.0], [3.0, 4.0]])
        array = tensor.numpy()
        assert isinstance(array, np.ndarray)
        assert array.shape == (2, 2)
        
        # NumPy to TensorFlow
        numpy_array = np.array([[1.0, 2.0], [3.0, 4.0]])
        tensor = tf.constant(numpy_array)
        assert isinstance(tensor, tf.Tensor)
        assert tensor.shape == (2, 2)
        
        print("✓ TensorFlow <-> NumPy interop OK")

    def test_backend(self):
        assert keras.backend.backend() == "tensorflow"
        assert np.__version__.startswith("1.26.")
